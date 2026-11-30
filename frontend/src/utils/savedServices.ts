import { useEffect, useState } from "react";

const storageKey = "haqi.saved-services.v1";

function readSavedServices(): string[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(storageKey) ?? "[]");
    return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
  } catch {
    return [];
  }
}

export function useSavedServices() {
  const [savedServices, setSavedServices] = useState(readSavedServices);

  useEffect(() => {
    function sync(event: StorageEvent) {
      if (event.key === storageKey || event.key === null) setSavedServices(readSavedServices());
    }

    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  function toggleSavedService(slug: string): boolean {
    const saved = readSavedServices();
    const next = saved.includes(slug) ? saved.filter((item) => item !== slug) : [...saved, slug];

    try {
      localStorage.setItem(storageKey, JSON.stringify(next));
      setSavedServices(next);
      return true;
    } catch {
      return false;
    }
  }

  return { savedServices, toggleSavedService };
}
