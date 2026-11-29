"use client";

import { RefreshCw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";

/** Offers a reload when a new service worker has installed and is waiting. */
export function UpdatePrompt() {
  const [waiting, setWaiting] = useState<ServiceWorker | null>(null);
  const accepted = useRef(false);

  useEffect(() => {
    if (!("serviceWorker" in navigator)) return;
    let reg: ServiceWorkerRegistration | undefined;
    const check = () => reg?.waiting && navigator.serviceWorker.controller && setWaiting(reg.waiting);
    const onFound = () => reg?.installing?.addEventListener("statechange", check);
    navigator.serviceWorker.getRegistration().then((r) => {
      reg = r;
      check();
      reg?.addEventListener("updatefound", onFound);
    });
    // Reload only after the user accepted; first install also fires controllerchange (clientsClaim).
    const onControllerChange = () => {
      if (accepted.current) window.location.reload();
    };
    navigator.serviceWorker.addEventListener("controllerchange", onControllerChange);
    return () => {
      reg?.removeEventListener("updatefound", onFound);
      navigator.serviceWorker.removeEventListener("controllerchange", onControllerChange);
    };
  }, []);

  if (!waiting) return null;
  return (
    <div
      role="status"
      className="print:hidden fixed inset-x-4 bottom-20 z-40 mx-auto flex max-w-sm items-center gap-3 rounded-lg border border-line bg-surface px-4 py-3 shadow-[0_4px_16px_rgb(23_56_46/0.14)] lg:bottom-6"
    >
      <p className="flex-1 text-sm text-ink">Update available</p>
      <Button size="sm" onClick={() => {
          accepted.current = true;
          waiting.postMessage({ type: "SKIP_WAITING" });
        }}>
        <RefreshCw aria-hidden className="size-3.5" />
        Reload
      </Button>
    </div>
  );
}
