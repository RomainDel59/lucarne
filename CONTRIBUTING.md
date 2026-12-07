# Contributing

Thank you for improving Lucarne.

## Ground rules

- Keep repository content, code, comments, logs, and documentation in English. The README is the only document that is translated: translations live in `docs/translations/` as `README.<language>.md` and must be updated together with `README.md`.
- Keep English as the source UI language and update French translations for user-visible changes.
- Preserve user isolation in every query and file operation.
- Avoid unbounded YouTube requests. Collection work must remain batched and sequential.
- Add tests for behavior changes and security boundaries.
- Do not add analytics, advertisements, tracking pixels, or YouTube account requirements.
- In the web interface, reuse Nextcloud components, icons and theme variables instead of declaring new styles. Only elements Nextcloud does not provide, such as video thumbnails, have their own styles, and those read Nextcloud CSS variables directly.

## Checks

Create a Python 3.12 environment and install the development dependencies:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
```

Run before opening a pull request:

```sh
ruff check src tests .github/scripts
pytest
(cd frontend && npm ci && npm run build)
docker build --pull -t lucarne:test .
docker run --rm --entrypoint python lucarne:test -m compileall -q /app/src
```

Keep changes focused and explain any storage or API compatibility impact in the pull request.

## Web interface

The interface is a Vue 3 application in `frontend/`, built with Vite into `static/js/lucarne-main.js` and `static/css/lucarne.css`. These two generated files are not committed. Run `npm run build` in `frontend/` to produce them for a local run, or `npm run dev` to rebuild on every change. The Docker image builds them itself. Building them outside Docker requires Node.js 20.11 or later.

Keep `@nextcloud/vue` and the related libraries on the versions used by the Nextcloud release you target, so the interface looks exactly like the other apps. Every translatable string is written as `t('English text')` and must exist in `static/i18n/fr.json`; a test checks it.

## Localization

The interface language is the Nextcloud language of the user: the front-end sends it as the `Accept-Language` header of every request, and the dates use the Nextcloud locale. The language of the YouTube titles and descriptions is a single instance setting, chosen in Administration among the supported languages. It is initialized from the Nextcloud language of the first administrator, read when an administrator first opens Lucarne because only an administrator may list the administrator group; English is used until then. English strings are the source strings, written as `t('English text')` in the web interface. Runtime web translations live in `static/i18n/<language>.json`, where `en.json` is empty because English needs no translation; Nextcloud application metadata translations live in `l10n/`.

When adding a language:

1. Copy `static/i18n/fr.json` to the new locale name.
2. Translate every value without changing the keys or placeholders such as `{count}`.
3. Add the matching Nextcloud `l10n/<language>.json` and `.js` files.
4. Add the language code to `SUPPORTED_LANGUAGES` in `src/localization.py`.
5. Add the language to `languageOptions` in `frontend/src/views/AdminView.vue`, so administrators can choose it for the YouTube metadata.

## Releasing

Every pull request merged into `master` publishes a release; `master` accepts no other push. The release workflow commits nothing: it tags the merge commit and fills the version in what it publishes.

- **Version**: computed from the last tag. Label the pull request `major` or `minor` to choose the bump; without a label, it is a patch. The repository never holds the version: `appinfo/info.xml`, `pyproject.toml` and `frontend/package.json` keep `0.0.0`, and the image receives the real one when it is built.
- **Release notes**: the pull request description, written for the people who use Lucarne, following the pull request template. Empty sections and the comments of the template are left out.
- **What is published**: the container image (`<version>`, `<major>.<minor>` and `latest`), then a GitHub release holding the notes, the `info.xml` of the version, and the App Store archive `lucarne-<version>.tar.gz`. That archive has a single top-level `lucarne` folder with `appinfo/info.xml` and a `CHANGELOG.md` made of the release notes, which the store shows for the version.
- **Nextcloud App Store**: a last job signs the archive with the key of the app certificate and publishes it through the [App Store API](https://nextcloudappstore.readthedocs.io/en/latest/api/restapi.html#publish-a-new-app-release). It runs in the `appstore` environment, which only `master` may use and which holds the secrets `APPSTORE_SIGNING_KEY` (the private key of the certificate) and `APPSTORE_TOKEN` (the App Store API token of the app owner). If it fails, it can be run again from the Actions tab once the cause is fixed.

## Try Lucarne in a local Nextcloud

`dev/docker-compose.yml` starts a disposable Nextcloud 35 with PostgreSQL and the HaRP proxy used by AppAPI. It is for local development only: credentials are trivial, so never expose it to a network. Ports `8080`, `8780`, and `8782` must be free.

Start the stack and wait until Nextcloud is installed (a few minutes on first start):

```sh
docker compose -f dev/docker-compose.yml up -d
docker compose -f dev/docker-compose.yml exec -u www-data nextcloud php occ status
```

Register the HaRP deploy daemon, then install Lucarne:

```sh
docker compose -f dev/docker-compose.yml exec -u www-data nextcloud php occ \
  app_api:daemon:register harp_dev "HaRP (dev)" docker-install http harp:8780 http://nextcloud \
  --net lucarne-dev --harp --harp_frp_address harp:8782 --harp_shared_key dev-only-shared-key --set-default

docker compose -f dev/docker-compose.yml exec -u www-data nextcloud php occ \
  app_api:app:register lucarne harp_dev --info-xml /lucarne/info.xml --wait-finish
```

With Git Bash on Windows, prefix these commands with `MSYS_NO_PATHCONV=1` so `/lucarne/info.xml` is not rewritten into a Windows path.

Open <http://localhost:8080> and sign in as `admin` with password `admin`. Lucarne appears in the top menu. The installed image is the `latest` one referenced by `appinfo/info.xml`, so it is the last published release rather than your working tree.

Remove everything, including volumes and the application container, when finished:

```sh
docker compose -f dev/docker-compose.yml exec -u www-data nextcloud php occ app_api:app:unregister lucarne
docker compose -f dev/docker-compose.yml down -v
```

