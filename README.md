# youtube-to-m3u8

A personal M3U playlist generator for public YouTube Live channels (e.g., free-to-air news broadcasts), using `yt-dlp` + GitHub Actions for auto-refreshing.

**Usage note:** For use only with public/free YouTube channels that you personally watch. Do not add paid or DRM-protected streams—doing so is outside the scope of this tool and violates the service providers' Terms of Service (ToS).

## How it works

1. `channels.txt` contains a list of YouTube channels (in the format `Name|tvg-id|Group|URL`).
2. `generate_m3u.py` calls `yt-dlp -g` for each channel to retrieve the HLS (`.m3u8`) URL directly from the ongoing live stream.
3. The output is written to `playlist.m3u` in standard M3U format, with the `group-title` attribute set according to the "Group" column for each channel. This allows IPTV applications like TiviMate to automatically organize channels into categories (e.g., "News," "Entertainment," "Religious").
4. GitHub Actions (`update-playlist.yml`) executes steps 2–3 every 4 hours and commits any changes to `playlist.m3u`—this is necessary because YouTube HLS URLs expire after a few hours.

## Setup

### 1. Create a GitHub repository

Create a new repository (can be private) on GitHub, then clone it to your local machine.

### 2. Copy the files to the repository

Copy `generate_m3u.py`, `channels.txt`, `requirements.txt`, and the `.github/workflows/update-playlist.yml` file into your repository.

### 3. Configure `channels.txt`

Edit `channels.txt` to add or remove entries for the YouTube Live channels you wish to include. Format:

```
Channel Name|tvg-id|Group|https://www.youtube.com/channel/<CHANNEL_ID>/live
```

The **Group** field is flexible—it determines the category under which the channel appears in your IPTV application (e.g., `News`, `Entertainment`, `Religious`, `Sports`). Channels with the same Group value will be grouped together.

### 4. Local test (optional but recommended)

```bash
pip install -r requirements.txt
python generate_m3u.py
cat playlist.m3u
```

Ensure that `playlist.m3u` contains entries with URLs that begin with `https://` and end with (or contain) `.m3u8`.

### 5. Push to GitHub

```bash
git add .
git commit -m "Initial commit"
git push
```

### 6. Enable Actions

- Open the **Actions** tab in your GitHub repository and accept the prompt to enable workflows, if it appears.
- Go to **Settings → Actions → General → Workflow permissions** and select **Read and write permissions** so that the job can commit changes back to the repository.
- Run the workflow manually once (using the **Run workflow** button on the Actions tab) to ensure everything is working correctly.

### 7. Use the playlist in an IPTV application

Once at least one successful commit has been made, the playlist can be accessed via a raw URL:

```
https://raw.githubusercontent.com/<username>/<repo-name>/main/playlist.m3u
```

Enter this URL into your IPTV application (VLC, Tivimate, etc.) as a playlist source. Since the workflow runs every 4 hours, your IPTV application will always retrieve fresh HLS URLs whenever the playlist is refreshed.

## Adding more channels

Add a new line to `channels.txt` using the same format
(`Name|tvg-id|Group|URL`). Ensure that the URL used is for a public YouTube channel (ending in `/live`), not a private/unlisted video or a paid broadcast.

## If you encounter the error: "Sign in to confirm you're not a bot"

YouTube may occasionally flag IP addresses associated with GitHub Actions (or other cloud providers) as suspicious, requiring authentication before providing a stream URL. This is not a bug in the script; it requires the addition of cookies from a logged-in YouTube account.

**Before you begin — a note on security:** It is highly recommended to use a secondary or dedicated Google account for this purpose, rather than your primary personal account. Repeated automated extraction using an account's cookies could—though rarely—cause that account to be flagged by YouTube. If this happens to a secondary account, the impact is minimal; if it happens to your primary account, it could be quite troublesome.

1. **Log in to YouTube** in your browser using the account you intend to use.
2. **Export your cookies from an Incognito/Private window, and do not use that window for further browsing.** This is the most critical step: as a security feature, Google rotates session cookies as soon as the session is actively used for browsing. Once rotated, any previously exported `cookies.txt` file becomes invalid, even if it was exported only a few hours prior. To ensure the cookies remain valid for longer:
- Locate your cookie-exporter extension in the browser's extension settings page (`chrome://extensions`) and enable the option **"Allow in Incognito."** - Open a new **Incognito/Private window** and log in to the YouTube account
(or use an existing session that is already logged in via cookie import), go to
youtube.com, and then export the cookies from there. 
- Once the export is complete, **close the Incognito window**
