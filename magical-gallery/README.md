# Magical Gallery

A modern static anime wallpaper gallery site. Recreated as a clean,
self-contained HTML / CSS / vanilla JavaScript implementation of
the original `magicalgallery` concept.

## Features

- 9 hand-picked anime wallpapers
- Responsive 1 / 2 / 3 column grid
- Live search across wallpaper titles and tags
- One-click download per wallpaper
- Zero build step — just open `index.html`

## Run locally

Because the page is a pure static site you can open it straight away:

```bash
open magical-gallery/index.html
```

Or, if you want a proper dev server with clean URLs:

```bash
cd magical-gallery
python3 -m http.server 8000
# then browse to http://localhost:8000
```

## Structure

```
magical-gallery/
├── index.html         # Page layout
├── styles.css         # Styling (design-system variables + grid)
├── app.js             # Wallpaper data, rendering, search, downloads
└── images/
    └── wallpapers/    # PNG/JPEG previews for each wallpaper
```

## Adding a wallpaper

1. Drop the image into `images/wallpapers/`.
2. Add a new entry to the `wallpapers` array in `app.js`:

```js
{
  id: "my-new-wallpaper",
  title: "My New Wallpaper",
  image: "./images/wallpapers/my-new-wallpaper.png",
  resolution: "1920x1080",
  tags: ["tag-a", "tag-b", "tag-c"],
}
```

That's it — the grid, the count, and search will pick it up automatically.
