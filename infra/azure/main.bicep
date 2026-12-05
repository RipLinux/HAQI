// HAQI (حقي) — Azure for Students Infrastructure-as-Code (Bicep)
// Target Region: francecentral (verified policy-allowed on Azure for Students)
// NOTE: Template only. Do NOT deploy without explicit user approval.

@description('Azure region (must be one of the 5 policy-allowed regions for Azure for Students)')
@allowed([
  'francecentral'
  'germanywestcentral'
  'spaincentral'
  'switzerlandnorth'
  'denmarkeast'
])
param location string = 'francecentral'

@description('Environment tag (demo | staging | prod)')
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

@description('Allowed CORS origins (Static Web App URL)')
param corsOrigins string = 'https://localhost:5173'

var lawName = 'law-haqi-${envName}-frc'
var appiName = 'appi-haqi-${envName}-frc'
var acrName = toLower('acrhaqi${envName}${take(uniqueSuffix, 6)}')
var kvName = toLower('kv-haqi-${envName}-${take(uniqueSuffix, 6)}')
var stName = toLower('sthaqi${envName}${take(uniqueSuffix, 6)}')
var pgName = toLower('pg-haqi-${envName}-${take(uniqueSuffix, 6)}')
var caeName = 'cae-haqi-${envName}-frc'
var caBackendName = 'ca-haqi-backend-${envName}'
var swaName = 'swa-haqi-frontend-${envName}'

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

resource blobContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  name: '${storage.name}/default/official-source-snapshots'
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
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
      }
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
          env: [
            { name: 'ENVIRONMENT', value: 'production' }
            { name: 'ANONYMOUS_COOKIE_SECURE', value: 'true' }
            { name: 'CORS_ORIGINS', value: corsOrigins }
            { name: 'ADMIN_AUTH_MODE', value: 'oidc' }
            { name: 'RETRIEVAL_MODE', value: 'hybrid' }
            { name: 'OFFICIAL_WEB_SEARCH_ENABLED', value: 'true' }
            { name: 'OFFICIAL_WEB_SEARCH_PROVIDER', value: 'sitemap' }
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

resource staticWebApp 'Microsoft.Web/staticSites@2023-12-01' = {
  name: swaName
  location: 'westeurope' // Static Web Apps global control plane (Free tier)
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
