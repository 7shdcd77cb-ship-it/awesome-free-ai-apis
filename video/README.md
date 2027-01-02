# The iishkoRouter film

29 seconds at 60 fps, in Russian and English, as 1920×1080 and as 1080×1920 for phones, made with [Remotion](https://www.remotion.dev). One camera flies over one metro map: a request meets a gateway that refuses, the router opens four lines, the train goes on to the next gateway, then come the 25 tools and the catalogue.

```bash
cd video
npm install
npm run studio   # preview and edit in the browser
npm run render   # writes docs/iishkorouter-demo.mp4 and docs/iishkorouter-demo-en.mp4
npm run render:tall   # writes the vertical films to video/out/
```

| File | What it holds |
| :--- | :--- |
| `src/words.ts` | All texts in both languages |
| `src/timeline.ts` | When each scene starts, in seconds |
| `src/world.ts` | The two maps: lines, stations, train |
| `src/Film.tsx` | The camera, the headlines and the last frame |
| `sound.ts` | The score of each format. Every station that opens is a note, so the sound follows the timeline |

The numbers come from `data/catalog.json` at render time. The answers of the gateways are staged, and the film says so.

Remotion is free for individuals and for organizations of up to three people. Larger ones need [a license](https://www.remotion.dev/docs/license).
