# MS Browser — Android starter project

This project is a Python/Kivy browser shell with an Android WebView for real web pages.

## Important: Pydroid 3 vs APK building

- Use **Pydroid 3** to edit and test the Python source where its Android environment supports the required packages.
- **Pydroid 3 does not compile this project into an APK.**
- The included GitHub Actions workflow builds the APK for free in GitHub's cloud runner. A GitHub account and repository are required.

## Features in this starter

- Google search and URL navigation in Android WebView
- Custom colourful homepage with real website shortcut links
- Back, forward, home, refresh
- Multiple WebView tabs
- Incognito tabs that do not save submitted URLs to the app's local history
- Local bookmarks and basic navigation history
- Android DownloadManager integration for downloads initiated by a page
- Dark-mode setting (Android WebView force-dark where supported)

## Known limitations

This is a starter browser, not a complete Chrome replacement:
- Android/WebView controls some behaviour, cookies, permissions, pop-ups and downloads.
- Incognito mode here avoids saving URLs to this app's local history and disables WebView cache for that tab; it does **not** make browsing invisible to websites, your network, your ISP or your device.
- History records URLs submitted in the address bar, not every link tapped inside a page.
- Download history records downloads initiated through the WebView listener; Android's system Downloads app remains the authoritative download list.
- Some sites may behave differently from Chrome. Camera, microphone, location, file upload, notifications, password sync and extension support are not implemented.
- The overlay layout is a first version and may need device-specific adjustment for status/navigation bars.

## Build APK with GitHub Actions

1. Create a GitHub account if you do not have one.
2. Create a **new public repository** named `ms-browser`.
3. Upload all files and folders from this project to the repository root. `main.py`, `buildozer.spec`, and `.github/workflows/build.yml` must be at the root/paths shown.
4. Open the repository's **Actions** tab.
5. Select **Build MS Browser APK** and press **Run workflow** (or push to `main`).
6. Wait for the workflow to finish successfully.
7. Open the completed workflow run, scroll to **Artifacts**, and download `MS-Browser-debug-APK`.
8. Extract the ZIP and install the APK on your Android phone. Allow installation from that source if Android asks.

## Editing

- Main application: `main.py`
- APK settings: `buildozer.spec`
- Cloud build workflow: `.github/workflows/build.yml`

For a release-quality browser, the next development stage should move the WebView into a dedicated native Android layout and add proper permission handling, tab lifecycle, download management, and security testing.
