/** Manual cloud camera action test. No deployment or trigger needed.
 * Use only a Xiaomi client authorized for this API and your camera.
 * Enter values in private User Properties via your own trusted setup;
 * never commit or log tokens. This does not obtain/renew authorization.
 */
function freezerManualCloudTest() {
  const lock = LockService.getUserLock();
  if (!lock.tryLock(1000)) { console.log("TEST_ALREADY_RUNNING"); return; }
  try {
    const p = PropertiesService.getUserProperties();
    const config = {
      baseUrl: p.getProperty("XIAOMI_API_BASE"),
      clientId: p.getProperty("XIAOMI_CLIENT_ID"),
      deviceId: p.getProperty("XIAOMI_DEVICE_ID")
    };
    const token = p.getProperty("XIAOMI_ACCESS_TOKEN");
    if (!config.baseUrl || !config.clientId || !config.deviceId || !token) {
      console.log("XIAOMI_AUTHORIZATION_REQUIRED"); return;
    }
    const now = Date.now();
    if (now < Number(p.getProperty("FREEZER_TEST_NEXT_MS") || 0)) {
      console.log("TEST_COOLDOWN_ACTIVE"); return;
    }
    p.setProperty("FREEZER_TEST_NEXT_MS", String(now + 300000));
    let result;
    try {
      result = freezerCloudProbe(config, token, 1);
    } catch (_) {
      console.log("CONFIG_INVALID"); return;
    }
    if (result.status === "BACKOFF") {
      const raw = String(result.retryAfter || "");
      const delay = /^\d+$/.test(raw) ? Number(raw) * 1000 : Date.parse(raw) - now;
      p.setProperty("FREEZER_TEST_NEXT_MS", String(now + Math.max(900000, Number.isFinite(delay) ? delay : 0)));
    }
    console.log(result.status);
    if (result.status === "STREAM_ADDRESS_RECEIVED") console.log("FRESH_FRAME_NOT_YET_VERIFIED");
  } finally { lock.releaseLock(); }
}
