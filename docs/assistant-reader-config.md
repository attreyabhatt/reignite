# Backend-managed assistant reader settings (client 92+)

This is limited configuration for reader code already shipped in the Android
app. It does not download Kotlin, Dart, JavaScript, bytecode, new reader
algorithms, permissions or package allowlists. Existing builds 90/91 cannot use
it. One initial mobile release with the client integration is required; building
APKs/app bundles remains on hold at the user's request.

## Deploy and open the admin controls

The new model is `mobileapi.AssistantReaderConfig`, migration
`mobileapi/0006_assistantreaderconfig.py`. From the deployed Django `src` folder,
using its normal environment/settings, run the migration before using this API:

```sh
python manage.py migrate --noinput
python manage.py showmigrations mobileapi
```

Then open Django admin > Mobile API > Assistant reader configurations. Add a
draft with a label, FlirtFix client version range and JSON settings. The form's
collapsed **Schema and allowed settings** section displays an example and the
complete finite contract. Test affected fictional layouts before publication.
Select one draft in the list and use **Publish selected draft revision**.

Superusers can publish. Other staff need the model's separate **Can publish
assistant reader configuration** permission in addition to their normal model
access. Draft editing and publication are separate. Published revisions are
immutable through model/admin saves; deletions are disabled in admin. Admin
actions are recorded in the existing Django admin log.

## Example

```json
{
  "apps": {
    "co.hinge.app": {
      "enabled": true,
      "profiles": [
        {
          "min_version": 100,
          "max_version": 200,
          "aliases": {
            "composeChatRoot": ["newComposeChatRoot"]
          },
          "thresholds": {
            "header_max_bottom": 0.18
          }
        }
      ]
    }
  }
}
```

The draft's **client** version range refers to the FlirtFix Android version code
(92+). A profile's `min_version` / `max_version` refer to the installed **target
app's** Android version code, shown in the new layout diagnostics. The example
numbers and new ID are illustrative, not a fix to publish unchanged.

Aliases map a canonical ID understood by the app to new ID suffixes found in
diagnostics. Do not include `package:id/` prefixes. Supported canonical IDs and
parameter ranges are in `src/mobileapi/reader_contract.json` and the matching
Android asset. Omitted settings retain built-in behavior. Only one nonoverlapping
profile may match an installed app version. Up to four profiles per app are
allowed. An app-level `enabled: false` is a remote off switch for that reader.
It never changes the user's own app selection or Android permission.

Unknown apps/keys/canonical IDs, scripts, malformed types, duplicate aliases,
canonical collisions, overlapping version ranges, oversized payloads and
out-of-range numbers are rejected. Sender thresholds cannot be lowered below
the compiled conservative minimum. The message/character limits, editable and
password exclusions, DM/group/profile guards and consent behavior are compiled
and are not remotely configurable. Aliased header fields also stay outside
message collections and inside a fixed upper header band for metadata reads.

## Rollback

Select the older published revision, use **Duplicate selected revision as a
draft**, review its version ranges/settings, then publish the copy. The public
endpoint serves the most recently **published** matching revision (not the
most recently created draft). A new copy provides a distinct revision/ETag.
Publishing an empty `{"apps": {}}` restores built-in settings for targeted
clients. It is not necessary to delete history or edit a published row.

## Client fetch and cache

`GET /api/assistant-reader-config/?client_version=92` is public and read-only.
It returns schema version 1, revision, client version bounds and app settings.
No authentication, device ID, chat text, contact names or installed app versions
are sent. No draft is returned. With no eligible publication, revision 0 and
empty settings use the built-in readers. ETag / If-None-Match supports 304;
responses allow a five-minute public cache. Invalid stored published data gives
503 so a client keeps its previous validated cache.

The native service fetches only the fixed HTTPS endpoint on
`www.tryagaintext.com`, with redirects disabled. It starts while the assistant
is enabled, refreshes every 15 minutes, and may refresh from setup/status or
after a failed read, throttled to once per minute. Connect/read timeouts, a
body-read deadline and a 32 KiB limit bound the fetch. New settings are checked
against the shipped contract and current client version before activation.
Failures, 404s, HTML, invalid JSON or incompatible schemas retain the last
validated cache; no cache means built-in defaults. Publication is not instant:
polling and the HTTP cache can delay adoption.

Target app versions are looked up locally. They are rechecked before capture,
so a target app update cannot keep using a profile from a different version
range. Activating changed settings clears captured context, confirmation,
results and in-flight work through the existing service dismissal path.
Diagnostics show configuration revision and target version, with contents still
omitted. No new telemetry or transcript persistence was added.

## Limits and Play review

Renamed IDs and supported parameter adjustments can be fixed remotely. A new
UI structure or sender algorithm beyond the shipped reader still needs an app
release. The catalog itself is shipped data, not a remotely extensible DSL.
Keep the backend catalog and Android asset identical; changes to the catalog
require a compatible client release and appropriate version targeting.

This design is not a blanket Play policy exemption. Re-review the implemented
configuration mechanism and accessibility declaration before production. Google
restricts self-updating/downloaded executable code and requires accurate
accessibility scope/disclosure:

- https://support.google.com/googleplay/android-developer/answer/16559646
- https://support.google.com/googleplay/android-developer/answer/10964491

## Validation

Run isolated backend tests and a migration check from the repository root:

```powershell
.\venv\Scripts\python.exe src\manage.py test mobileapi reignitehome --settings=reignitehome.test_settings --noinput
.\venv\Scripts\python.exe src\manage.py makemigrations --check --dry-run --settings=reignitehome.test_settings
```

Schema cases are shared with native unit tests. Coverage includes publication,
version targeting, out-of-order draft publication, immutable revisions,
copy/rollback, ETags, corrupt data, permissions and read-only admin rendering.
These settings force isolated in-memory SQLite; no production migration or
deployment was performed as part of implementation.
