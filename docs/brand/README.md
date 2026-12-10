# Project artwork and demo

The wordmark and social card reuse the application's existing robot icon and
add original vector layouts. The desktop executable retains the existing icon.
Artwork is distributed under the repository's MIT license.

- `logo.svg` is the editable wordmark; `logo.png` is its raster fallback.
- `social-preview.svg` is the editable social card.
- `social-preview.png` is the GitHub-ready 1280 × 640 image, under 1 MB.
- `../media/application.png` captures the real application with synthetic data.
- `../media/offline-pipeline.gif` demonstrates the working offline pipeline in
  24 seconds. It uses actual GUI results, with an added step caption/progress bar.

To apply the social card to GitHub link previews, open the repository's
**Settings > General > Social preview > Edit > Upload an image** and choose
`social-preview.png`. See [GitHub's social preview documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview).

## Regenerate

On Windows, with the desktop dependencies and Pillow installed:

```powershell
python -B scripts/project_media.py --work C:\Build\FanucDemoSettings
```

The script copies only the synthetic LS inputs into an isolated workspace and
uses local demo settings. It calls the actual program, cross-reference,
dependency and comparison views. It does not load external user plugins,
connect to a controller or modify the source examples. Offscreen rendering
loads the Windows system fonts for legible captures; font files are not shipped.

Review the generated images and the animation before committing them. The
private work directory contains a small result receipt with program/reference
counts and the intended duration. It is not part of the public artwork.
