# KorouX Android app

A native Android app, built with React Native and a Kotlin service, connected to the same KorouX server as the
web dashboard: same login, same signals, same live engine.

**No Firebase, no Google services.** Alerts travel only between the phone and your server
(`koroux.chaliyaboy.com`):

```
KorouX engine ──signal──▶ your server ══ private WebSocket ══▶ KorouX service on the phone ──▶ notification
                                         (TLS, signals only)   (keeps the connection open)       + KorouX sound
```

- **The live service.** When you turn alerts on, a small background service in the app keeps one secure
  connection to your server. Android requires a quiet permanent notification while it runs: *"KorouX live
  alerts · Watching BTC · ETH · Gold · Silver"*. Apps that avoid Google services (Signal, ntfy, Gotify) work
  the same way.
- **Two signature sounds, each on its own Android channel:**
  - **New orders:** a rising three-note chime, for new orders and fills (act on these).
  - **Trade updates:** a soft two-note tone, for stop moves and closed trades.

  You can change either channel's volume or vibration in Android Settings, independently.
- **Nothing is lost.** After a dead zone, a reboot or deep sleep, the service fetches any signals it missed
  and shows them. It restarts automatically after a reboot or an app update.
- **Quiet while the app is open.** The app plays the sound and shows its own banner instead.

---

## 1. Get the APK

### Option A: build it on GitHub (recommended)
This needs nothing installed on your computer.

**Create your upload key, once.** This key signs every version, so updates install over the old one. On
any computer with Java (or on the VPS), run:
```bash
keytool -genkeypair -v -storetype PKCS12 -keystore koroux-upload.keystore -alias koroux \
  -keyalg RSA -keysize 2048 -validity 10000
base64 -w0 koroux-upload.keystore > koroux-upload.keystore.b64      # on macOS: base64 -i koroux-upload.keystore
```
Keep `koroux-upload.keystore` and its password safe, and back it up. **If you lose it, future versions can't
update the installed app.**

**Add four repository secrets.** On GitHub, open **nearbyescape/R15 → Settings → Secrets and variables →
Actions → New repository secret**:

| Name | Value |
|---|---|
| `KX_UPLOAD_KEYSTORE_BASE64` | the contents of `koroux-upload.keystore.b64` |
| `KX_UPLOAD_STORE_PASSWORD` | the keystore password |
| `KX_UPLOAD_KEY_ALIAS` | `koroux` |
| `KX_UPLOAD_KEY_PASSWORD` | the key password (the same as the keystore password unless you chose another) |

**Build.** Open **Actions → Android APK → Run workflow**, choose the branch, and run it. After about 15–25
minutes, download **KorouX-android** from the run's *Artifacts*. It's a zip containing `KorouX-1.0.0-N.apk`.

### Option B: build on your own computer
You need Node 22, JDK 17 and the Android SDK (Android Studio installs it).
```bash
cd mobile && npm ci
npx expo prebuild -p android --clean
cd android
export ORG_GRADLE_PROJECT_KX_UPLOAD_STORE_FILE=/path/to/koroux-upload.keystore
export ORG_GRADLE_PROJECT_KX_UPLOAD_STORE_PASSWORD=...  ORG_GRADLE_PROJECT_KX_UPLOAD_KEY_ALIAS=koroux  ORG_GRADLE_PROJECT_KX_UPLOAD_KEY_PASSWORD=...
./gradlew assembleRelease
# -> android/app/build/outputs/apk/release/app-release.apk
```

## 2. Install it on the phone
1. Copy the APK to the phone (WhatsApp to yourself, Google Drive, a USB cable…) and tap it.
2. Android asks to allow installs from that app (Files, Chrome, Drive…). Allow it, go back, and tap **Install**.
3. Open **KorouX**, sign in with your user ID and password, tick *Are you ready for the trade?* and tap **Log in**.

## 3. Turn on live alerts
1. Go to the **You** tab (or **Signals**) and tap **Enable notifications**, then **Allow**.
2. KorouX then asks to *run unrestricted / ignore battery optimisation*. Tap **Allow**. Without this, Android
   can delay alerts by many minutes while the phone sleeps.
3. Tap **▶ New order** and **▶ Trade update** under *KorouX sounds* to hear both sounds.
4. On the **Signals** tab, tap **Send test alert**, then lock the phone: the notification should arrive with
   the new-order chime within a second or two.

### Extra step on Xiaomi, Redmi, POCO, Oppo, Realme, Vivo, OnePlus and Samsung phones
These brands add their own battery managers on top of Android, and they are the most common reason
background alerts stop. Set KorouX as follows:

| Phone | Setting |
|---|---|
| **Xiaomi / Redmi / POCO** (MIUI / HyperOS) | Settings → Apps → Manage apps → KorouX → **Autostart: on**, **Battery saver: No restrictions**. Then, in Recent apps, long-press KorouX → **Lock** (padlock) |
| **Samsung** (One UI) | Settings → Apps → KorouX → Battery → **Unrestricted**. Settings → Battery → Background usage limits → **Never sleeping apps** → add KorouX |
| **Oppo / Realme** (ColorOS) | Settings → Apps → App management → KorouX → **Allow auto launch**; Battery usage → **Allow background activity** |
| **Vivo** (Funtouch / OriginOS) | Settings → Battery → Background power consumption → KorouX → **Allow**; i Manager → App manager → Autostart → KorouX on |
| **OnePlus** (OxygenOS) | Settings → Apps → KorouX → Battery → **Don't optimise / Unrestricted** |

The exact menu names vary by version; searching Settings for "autostart" or "battery" usually finds them.

## Updating the app
1. In `mobile/app.json`, raise `expo.version` (e.g. `1.0.1`) **and** `expo.android.versionCode` (e.g. `2`).
2. Build again (step 1), then install the new APK over the old one. You stay signed in, and alerts keep working.

## Server side
Nothing extra is needed. The phone uses the same `/ws` WebSocket as the dashboard (in a lightweight
signals-only mode) and `/api/signals` for catch-up. Long-lived WebSockets must pass through your reverse
proxy:
- The provided nginx config already does this (`/ws` with a 1-hour read timeout; the app pings every 30 s).
- In Nginx Proxy Manager, make sure **Websockets Support** is on.

## Checking that alerts are working
- **On the phone:** the *You* tab shows the alert link: **● connected** with the last contact with your server and
  the last alert. The service pings your server and fetches missed signals every 15 minutes, also while the phone
  sleeps, so "last contact" should never be more than about 15 minutes old.
- **On the web admin page:** the *Users* table shows each user's **phone alerts** column (connected now, or when
  last seen), and every signal's log line says how many phone links received it live.
- **After signing in again** (password change, sign-out, reinstall) alerts resume by themselves; no need to
  re-enable them.

## Troubleshooting
| Symptom | Fix |
|---|---|
| No permanent "KorouX live alerts" notification after enabling | Open KorouX once, go to You → Enable notifications again; check Android Settings → Apps → KorouX → Notifications is on |
| *You* tab says "Alert link not connected" for more than 15 minutes | Battery optimisation or the phone brand's battery manager (table above); then reopen the app once |
| Alerts arrive late or only when you open the app | Battery optimisation or the phone brand's battery manager (table above) |
| "KorouX: please sign in again" notification | The session ended (signed out elsewhere, password reset). Open the app and sign in; alerts resume |
| Alerts arrive without sound | Update to 1.0.2 or later (it recreates the alert channels with the KorouX sounds). Then **You → Sound & alert settings**: check that *New orders* and *Trade updates* have sound on, raise the **notification** volume, and turn off Silent / Do Not Disturb (or allow KorouX as an exception) |
| "App not installed" when updating | The new APK was signed with a different key. Use the same upload key every time (or uninstall first) |
| The status says "Reconnecting…" | The phone has no internet, or the server or proxy is down: check `docker compose ps` on the VPS |
