// HAQI (حقي) — Azure for Students Production-Hardened Infrastructure-as-Code (Bicep)
// Target Region: francecentral (verified policy-allowed on Azure for Students)
// NOTE: Template only. Validated locally with `az bicep build` & `az bicep lint`. Do NOT deploy without explicit user approval.

@description('Azure region (must be one of the 5 policy-allowed regions for Azure for Students)')
@allowed([
  'francecentral'
  'germanywestcentral'
  'spaincentral'
  'switzerlandnorth'
  'denmarkeast'
])
param location string = 'francecentral'

@description('Static Web Apps control-plane region (Azure SWA supports 5 global regions)')
@allowed([
  'westeurope'
  'centralus'
  'eastus2'
  'westus2'
  'eastasia'
])
param swaLocation string = 'westeurope'

@description('Environment tag (demo | staging | prod)')
@allowed([
  'demo'
  'staging'
  'prod'
])
param envName string = 'demo'

@description('Globally unique suffix for ACR, Key Vault, Storage, and PostgreSQL')
param uniqueSuffix string = uniqueString(resourceGroup().id)

@description('PostgreSQL administrator username')
param pgAdminUser string = 'haqiadmin'

@secure()
@description('PostgreSQL administrator password (supplied at deploy time, never committed)')
param pgAdminPassword string

@description('Container image for HAQI FastAPI backend')
param backendImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

@description('Allowed CORS origins (Static Web App HTTPS URL)')
param corsOrigins string = 'https://localhost:5173'

@description('Microsoft Entra ID Tenant ID for server-side OIDC admin/reviewer auth')
param oidcTenantId string = ''

@description('Microsoft Entra ID API Audience URI')
param oidcAudience string = ''

var lawName = 'law-haqi-${envName}-frc'
var appiName = 'appi-haqi-${envName}-frc'
var acrName = toLower('acrhaqi${envName}${take(uniqueSuffix, 6)}')
var kvName = toLower('kv-haqi-${envName}-${take(uniqueSuffix, 6)}')
var stName = toLower('sthaqi${envName}${take(uniqueSuffix, 6)}')
var pgName = toLower('pg-haqi-${envName}-${take(uniqueSuffix, 6)}')
var caeName = 'cae-haqi-${envName}-frc'
var caBackendName = 'ca-haqi-backend-${envName}'
var swaName = 'swa-haqi-frontend-${envName}'

// Built-in Azure RBAC role definition IDs (least privilege)
var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
var kvSecretsUserRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
var storageBlobContribRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: lawName
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appiName
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
  }
}

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: acrName
  location: location
  sku: { name: 'Basic' }
  properties: {
    adminUserEnabled: false
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: kvName
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
  }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: stName
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource blobContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'official-source-snapshots'
  properties: {
    publicAccess: 'None'
  }
}

resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2023-12-01-preview' = {
  name: pgName
  location: location
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    version: '16'
    administratorLogin: pgAdminUser
    administratorLoginPassword: pgAdminPassword
    storage: {
      storageSizeGB: 32
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
  }
}

resource pgDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-12-01-preview' = {
  parent: postgres
  name: 'haqi'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource pgExtensions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: postgres
  name: 'azure.extensions'
  properties: {
    value: 'VECTOR'
    source: 'user-override'
  }
}

resource pgRequireSsl 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2023-12-01-preview' = {
  parent: postgres
  name: 'require_secure_transport'
  properties: {
    value: 'ON'
    source: 'user-override'
  }
}

// Allow Azure internal services only (no 0.0.0.0-255.255.255.255 public internet exposure)
resource pgFirewallAzure 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-12-01-preview' = {
  parent: postgres
  name: 'AllowAzureServicesOnly'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource kvDatabaseUrlSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'database-url'
  properties: {
    value: 'postgresql+psycopg2://${pgAdminUser}:${pgAdminPassword}@${postgres.properties.fullyQualifiedDomainName}:5432/haqi?sslmode=require'
  }
}

resource containerEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: caeName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

resource backendApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: caBackendName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
      }
      secrets: [
        {
          name: 'database-url'
          keyVaultUrl: kvDatabaseUrlSecret.properties.secretUri
          identity: 'system'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'haqi-backend'
          image: backendImage
          resources: {
            cpu: json('1.0')
            memory: '2Gi'
          }
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: '/api/v1/health'
                port: 8000
              }
              initialDelaySeconds: 15
              periodSeconds: 30
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/api/v1/ready'
                port: 8000
              }
              initialDelaySeconds: 10
              periodSeconds: 15
            }
          ]
          env: [
            { name: 'DATABASE_URL', secretRef: 'database-url' }
            { name: 'ENVIRONMENT', value: 'production' }
            { name: 'ANONYMOUS_COOKIE_SECURE', value: 'true' }
            { name: 'ANONYMOUS_COOKIE_SAMESITE', value: 'lax' }
            { name: 'CORS_ORIGINS', value: corsOrigins }
            { name: 'ADMIN_AUTH_MODE', value: 'oidc' }
            { name: 'OIDC_TENANT_ID', value: oidcTenantId }
            { name: 'OIDC_AUDIENCE', value: oidcAudience }
            { name: 'RATE_LIMIT_ENABLED', value: 'true' }
            { name: 'RETRIEVAL_MODE', value: 'hybrid' }
            { name: 'OFFICIAL_WEB_SEARCH_ENABLED', value: 'true' }
            { name: 'OFFICIAL_WEB_SEARCH_PROVIDER', value: 'sitemap' }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsights.properties.ConnectionString }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 2
      }
    }
  }
}

// Least-privilege RBAC assignments for Backend Managed Identity
resource backendAcrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(acr.id, backendApp.id, 'acrpull')
  scope: acr
  properties: {
    principalId: backendApp.identity.principalId
    roleDefinitionId: acrPullRoleId
    principalType: 'ServicePrincipal'
  }
}

resource backendKvSecretsUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, backendApp.id, 'kvsecretsuser')
  scope: keyVault
  properties: {
    principalId: backendApp.identity.principalId
    roleDefinitionId: kvSecretsUserRoleId
    principalType: 'ServicePrincipal'
  }
}

resource backendBlobContrib 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, backendApp.id, 'blobcontrib')
  scope: storage
  properties: {
    principalId: backendApp.identity.principalId
    roleDefinitionId: storageBlobContribRoleId
    principalType: 'ServicePrincipal'
  }
}

resource staticWebApp 'Microsoft.Web/staticSites@2023-12-01' = {
  name: swaName
  location: swaLocation
  sku: {
    name: 'Free'
    tier: 'Free'
  }
  properties: {}
}

output backendUrl string = 'https://${backendApp.properties.configuration.ingress.fqdn}'
output frontendDefaultHostname string = staticWebApp.properties.defaultHostname
output postgresHost string = postgres.properties.fullyQualifiedDomainName
output acrLoginServer string = acr.properties.loginServer
output keyVaultUri string = keyVault.properties.vaultUri
