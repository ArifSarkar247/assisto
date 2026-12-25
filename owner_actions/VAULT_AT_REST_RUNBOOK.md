# Vault at rest — production run (LEAD only, after a backup)

**সংক্ষেপে (বাংলা):** সার্ভারে আগে থেকে থাকা ভল্টের ফাইলগুলো এখন সাধারণ (এনক্রিপ্ট ছাড়া) অবস্থায় আছে।
নিচের কমান্ড প্রতিটি ফাইল আলাদা চাবি দিয়ে এনক্রিপ্ট করে, নাম বদলে এলোমেলো করে দেয়, আর পুরোনো খোলা কপি মুছে দেয়।
আগে ব্যাকআপ, তারপর dry-run, তারপর আসল রান, তারপর verify। বারবার চালালে কোনো ক্ষতি নেই।
ব্যবহারকারী নিজের ফাইল আগের মতোই খুলতে পারবেন; অ্যাডমিন, লগ বা অন্য কেউ পারবে না।

Code: `backend/core/vault_at_rest.py`, command `backend/core/management/commands/vault_encrypt_at_rest.py`,
tests `backend/core/tests_vault_at_rest.py`, `backend/web/tests_vault_at_rest_admin.py` (branch `ci/vault-encrypt-at-rest`).

## What changes once the branch is deployed (before the command runs)
- Every NEW upload is sealed before it touches disk (envelope: random AES-256-GCM key per file, wrapped by the
  server key; owner id + document id bound as AAD) and stored as `media/vault/<random>.avr`.
- `/api/v1/documents/<id>/file` decrypts only for the owner's own authenticated request (staff/superuser/others: 404).
  Family shares the owner made (FamilyDocShare, revocable) keep working through the same decrypt helper.
- Old plain files keep being served to their owner until the command seals them (no outage).
- The signed media path `/api/v1/m/vault/...` refuses a sealed vault object (404, no X-Accel).
- Audit rows `document.create/delete` no longer store the title.
- No migration.

## Key decision (do it BEFORE step 3, never change it afterwards)
- Default: the key is derived from `SECRET_KEY` (same as CCTV objects / seller documents).
  Then **SECRET_KEY must never be rotated** without first pinning the old derived key.
- Recommended: set a dedicated key in `backend/.env` (never commit it; also copy it into `owner_private`):
  ```
  VAULT_AT_REST_KEY=<output of: python3 -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())">
  ```
  then restart the service (`sudo systemctl restart assisto` — the service name used by deploys).
  If this key is ever lost, every sealed vault file is unreadable. Keep two copies (server .env + owner_private).

## Exact steps
All commands as `ubuntu`, from `/home/ubuntu/assisto/backend`, with the venv python. Respect the server load rule
(load5 < 4; wrap heavy steps in `~/assisto/bin/heavy.sh` if available).

1. **Deploy** the merged branch as usual (backup is part of deploy) and confirm `/health` is OK.
2. **Backup (mandatory, separate from the deploy one):**
   ```
   cd /home/ubuntu/assisto && ~/assisto/bin/heavy.sh bash migration/backup.sh
   ```
   Confirm the new `assisto_backup_*.tar.gz.enc` exists and its log says media was included (`[2/5] media uploads`).
   Write down the file name in STATUS.
3. **Dry run (writes nothing):**
   ```
   cd /home/ubuntu/assisto/backend
   ../.venv/bin/python manage.py vault_encrypt_at_rest --dry-run
   ```
   Expect `DRY-RUN would_seal=<N> ... audit_titles_would_scrub=<M>`. `missing=` means a row points at a file that
   no longer exists (nothing to encrypt; report the count). Output never contains a file name or title.
4. **Real run (resumable):**
   ```
   nice -n15 ionice -c3 ../.venv/bin/python manage.py vault_encrypt_at_rest
   ```
   Expect `DONE done=<N> ...`. If it stops for any reason, just run the same command again (sealed files are
   skipped; `--start-after <last_id>` skips faster). `problem id=<n> result=failed` lines: that file was left
   exactly as it was — re-run once; if it persists, report the ids (never open the file).
5. **Verify (must print OK, exit 0):**
   ```
   ../.venv/bin/python manage.py vault_encrypt_at_rest --verify
   ```
   `plain=0 bad=0 orphans=0` → done. `orphans>0` means plain files under `media/vault/` that no document points at
   (left by old deletes or an interrupted run). Shred them, then verify again:
   ```
   ../.venv/bin/python manage.py vault_encrypt_at_rest --shred-orphans --dry-run
   ../.venv/bin/python manage.py vault_encrypt_at_rest --shred-orphans
   ../.venv/bin/python manage.py vault_encrypt_at_rest --verify
   ```
6. **Smoke (made-up data only):** with a test account, upload a made-up image in the vault, open it in the app
   (must show), and check on disk that the newest `media/vault/*.avr` starts with `AVR1`
   (`head -c4 <file>`; do not open user files).
7. **STATUS line:** "vault at rest: sealed N, verify OK, backup <name>".

## Rollback
- Code rollback alone is NOT safe after step 4 (the old code would serve ciphertext). To roll back fully:
  restore `media/` and the DB from the step-2 backup, then deploy the previous build.
- Older backups taken before step 4 still contain plain copies (inside the encrypted backup archive). They age out
  with the normal backup retention; do not copy them anywhere new.

## Not covered here (phase 2)
- Phone-first vault (files encrypted on the phone, optional E2E backup, "move my documents to this phone",
  server copy deleted only after the user's own confirmation) — branch `ci/vault-phone-first`.
- End-to-end documents (`Document.e2e`, `AVE1`) and vault share links (`media/vault_share/`) are already
  ciphertext sealed on the phone; the command leaves them untouched.
