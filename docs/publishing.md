# Publishing

The app and these pages are published to GitHub Pages at https://einari.github.io/Ninja3D/ by
`.github/workflows/pages.yml`. It runs on every push to `main` (and by hand from the Actions tab).

| Step | What |
|---|---|
| `yarn install --immutable` | the locked dependencies (Node 26, Yarn 4 through corepack) |
| `yarn typecheck`, `yarn test` | a broken change is not published |
| `yarn build` | Vite builds the demo, `/viewer/`, `/game/` and `/scrub/` into `apps/web/dist`; `assets/` is its public folder, so models, music and pictures go with it. Paths are relative (`base: './'`), so it works under `/Ninja3D/` |
| `node tools/site/build.ts apps/web/dist` | renders `README.md` and `docs/*.md` into `dist/about.html` and `dist/docs/*.html`, with their pictures. Links between pages are rewritten; links to scripts and sources point at the repository. `todo.md` is left out |
| upload and deploy | the `dist` folder goes to the `github-pages` environment |

The pages need **Settings → Pages → Source: GitHub Actions** (set up once; the repository was configured that way).

Locally: `yarn build && node tools/site/build.ts` and `yarn workspace @ninja3d/web preview`.

## The screenshots

The pictures in `docs/images/` are taken from the running app with headless Chrome (`tools/shot/shot.ts`, and
`tools/compare/compare.ts` for the comparison sheet), saved as JPEG:

```sh
yarn dev
node tools/shot/shot.ts 'http://localhost:5190/#t=125&freeze' /tmp/demo 'wait:15000,shot:a'
node tools/shot/shot.ts 'http://localhost:5190/game/' /tmp/game 'wait:15000,shot:menu'
node tools/shot/shot.ts 'http://localhost:5190/scrub/#t=78.3' /tmp/scrub 'wait:20000,shot:a'
```

With software rendering a level takes about a minute to load: wait for it before the picture. The game starts
at once, without the menu, with `/game/?play&who=sean&level=swamp`; from the menu it starts by clicking **PLAY**.
