# MetaScrub

> A tiny, fully‑local command line tool that shows the invisible secrets in your photos (EXIF data) and then removes **all** metadata *without ever uploading the file*.

## Why?  
People often leak their location, device info, time stamps and more when they share photos. MetaScrub gives you a quick look‑alike *exposure check*, then lets you scrub the data right on your machine.

## Features

- **Scan** – display camera make/model, date/time and, if present, GPS coordinates + Google‑Maps link.
- **Scrub** – strip every EXIF tag.  The output file keeps the same image quality.
- Light‑weight – depends only on Pillow (already on most systems). No server or cloud.
- Simple commands – `python metascrub.py scan image.jpg` or `python metascrub.py scrub image.jpg`.

## Installation (one‑time)
```bash
pip install pillow
```

**Download** the `metascrub.py` file into any folder and run it with Python 3.  No extra requirements.

## Usage
```bash
# Show what the image reveals
python metascrub.py scan my-photo.jpg

# Remove all meta‑data and save a clean copy
python metascrub.py scrub my-photo.jpg --output my-photo_clean.jpg
````

## Screenshot of a scan
(Assuming a photo with GPS):

```
File: my-photo.jpg
============================================================

📍 GPS LOCATION FOUND
   Latitude : 37.7749
   Longitude: -122.4194
   Google Maps: https://www.google.com/maps/search/?api=1&query=37.7749,-122.4194

📷 Make: Canon
📷 Model: EOS 80D

============================================================
⚠️  This image contains metadata. Run 'scrub' to remove it.
```

## License
MIT – feel free to fork, sell your own variant, or embed it in a larger toolset.
