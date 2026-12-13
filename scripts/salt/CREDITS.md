# SALT · TOHEŞAR Journal

Private opening study. Two 14-second cuts, 24 fps, mixed for optional stereo playback. The desktop and portrait compositions use separate camera framing. The three shots are an editorial montage, not a record of a single journey or a manufacturer endorsement.

Footage by Alex Moliski via Pexels, from the local DISTANCE source collection. Retimed, reframed, color graded and cut to a new score. Source audio excluded.

- [Salt flats](https://www.pexels.com/video/aerial-view-of-car-driving-across-the-salt-flats-34476128/) — `34476128.source`
- [Steering wheel](https://www.pexels.com/video/classic-car-steering-wheel-close-up-34479400/) — `34479400.source`
- [Hands](https://www.pexels.com/video/vintage-road-trip-adventure-in-classic-car-35745345/) — `35745345.source`

[License](https://www.pexels.com/license/) · [Terms](https://www.pexels.com/terms-of-service/). Check the clip records and applicable terms before public release. Source clips stay outside Git.

The soundtrack is synthesized entirely by `score.py`. The title, light and scroll transitions live in `creative/salt/film.js` and `film.css`. The video files intentionally omit the wordmark so that type remains sharp across screens.

Rebuild with Python, NumPy and FFmpeg from the checkout root. Use an empty output directory to inspect a new cut before replacing the web encodes.

```sh
python scripts/salt/cut.py PATH_TO_DISTANCE OUTPUT_DIRECTORY
```
