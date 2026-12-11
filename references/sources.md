# Sources: collecting and organising

What you need is listed in `preflight.md` (section 5). This page is about getting it and keeping it in order.

## Listing sites

Housing sites (funda.nl in the Netherlands, Rightmove, Zillow, Immoscout and the like) usually block automated
clients, so a plain fetch of the listing page fails or returns an empty shell. So:

- **Open the listing in the user's own browser** if your agent can drive one. The user is a normal visitor there.
  Never try to get past a CAPTCHA or bot check; if one appears, ask the user to click through it.
- **Photos:** open the photo overview, read the image URLs from the page (the `img` `src` or `srcset` values) and
  take the largest size. CDN image URLs often download fine from the shell; otherwise save them through the browser.
  Downloading is a file download: tell the user what you will download (how many, from where) and get one yes for
  the batch. If you cannot reach the listing, ask the user to save the photos into `photos/` themselves.
- **Floor plans:** often an interactive viewer. Take a screenshot per floor at high zoom, and check whether it can
  show room sizes or dimension lines.
- **Brochure:** many listings link a PDF brochure (on the listing or the agent's own site). It often has more and
  larger photos, and plans with dimensions.
- **Measurement report:** some countries have a standard one (in the Netherlands a NEN 2580 "meetrapport"). Its
  plans have dimension lines on the inner faces of the walls: the best dimensions you will get.
- **Listing text:** ceiling height, build year, roof type, room sizes. Note them in `docs/spec.md`.

A listing's photos and plans belong to the agent or photographer. Keep them in the private project; never publish
them with the model.

## More façade views

The listing rarely shows every façade straight on. Try, in this order:

1. **Street View** (Google, Apple Look Around, Mapillary): screenshots of each façade visible from the street.
   Note the date: the house may have changed since.
2. **Aerial and oblique views** (map apps' satellite, 3D or bird's-eye modes, national aerial photography): roof
   shape, footprint, chimneys, dormers.
3. **National building datasets**, where they exist. In the Netherlands, 3D BAG (3dbag.nl) gives roof ridge and
   eave heights per building part from laser scanning, and the BAG/Kadaster gives the footprint. Other countries
   have similar open data; search for it.
4. **The user's own photos and tape measurements.** If they can get into the house, a short list of what to
   photograph and measure fills gaps faster than anything else.

All of it is evidence, but photos of the actual house beat derived data.

## PDFs

- Render pages to PNG: `python3 scripts/pdfrender.py in.pdf outdir --scale 3 --pages 6,7` (PyMuPDF, any platform,
  pages counted from 1) or on macOS `scripts/pdfrender.swift` (see its header).
- Brochure pages are often spreads with several photos. Render them at scale 2 or more: small renders are too
  coarse to measure on.
- Plans in a PDF are usually raster images. Render at scale 4–6 and calibrate pixels to mm on two or three long
  dimension lines. Floors can be at different scales: calibrate each one.

## Reading the plans

- Dimension lines in a measurement report measure **inner faces**. The dark wall bands give the wall thickness
  (exterior often 25–35 cm, interior 7–20 cm).
- `scripts/walls_from_plan.py plan.png` lists dark rectangles in a plan render as candidate walls. Coloured fills
  can show up as "walls"; check those areas on zoomed crops.
- Upper-floor plans don't line up exactly with the ground floor. Snap a wall that stands above a wall below to that
  wall, after checking which of the two plans the photos support.
- The middle of a house (hall, toilet, meter cupboard, stair) is the hardest to read. Zoom in and check it against
  interior photos.
- Write every wall as data: code, name, level, axis, position and span, height rule and openings (see
  `examples/build_model_example.py`). If you read positions from plan pixels, keep the pixel values in the data:
  they make later corrections traceable.

## Organising the photos (phase 2)

```
photos/
  index.md                 one line per photo: file | room or façade | looking toward | what it shows / proves
  facade-north/ facade-south/ facade-east/ facade-west/ roof/
  living-room/ kitchen/ ... (one folder per room, using the plan's room names)
  brochure/                full page renders, if there is a brochure
```

A photo can prove several things: list it under its main room and mention it in the other rooms' lines. End
`index.md` with the rooms and façades that have no photo, and the heights no photo shows. Those go to
`docs/open-questions.md`.
