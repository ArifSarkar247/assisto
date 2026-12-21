# Assisto হ্যান্ডওভার — Claude ছাড়া চালানোর বই

> ⏸️ **২১ ডিসেম্বর: Claude-এর কাজ বিরতিতে (PAUSE)।** সার্ভার নিজে চলে: SSL নবায়ন, রাতের R2 ব্যাকআপ ও সতর্কতা, ডিস্ক পরিষ্কার, uptime/crash সতর্কতা, রিবুটে চালু — §৭ দেখুন। রাতের Reality audit ও Perf 2 GB CI পরীক্ষা এখন লাল (পরীক্ষা-ব্যবস্থার সমস্যা, লাইভ নয়)।

হালনাগাদ: ১৬ ডিসেম্বর ২০২৬ · Repo: GitHub `ArifSarkar247/assisto` (PUBLIC — কখনো কোনো গোপন মান commit করবেন না)

এই একটি ফাইল + repo দিয়ে মালিক বা যেকোনো ডেভেলপার Assisto চালাতে, ঠিক করতে, deploy আর release করতে পারবেন।
নিয়ম: গোপন মান (key, password) এখানে কখনো লেখা হয় না — শুধু **কোথায় আছে** তা লেখা।

---

> ## 🚨 জরুরি — প্রথম ৩ ধাপ
> 1. **দেখুন কী ভাঙা:** ফোন/কম্পিউটার থেকে খুলুন `https://api.lifeassisto.com/api/v1/health` → ঠিক থাকলে `{"status":"ok",...}`।
>    না খুললে → নিচে "রানবুক ৪: সার্ভার বন্ধ"। ইমেইলে GitHub "uptime" ব্যর্থতার মেইল এলেও একই।
> 2. **সার্ভারে ঢুকে এক লাইনে অবস্থা দেখুন:**
>    ```bash
>    ssh ubuntu@16.4.105.173
>    systemctl --no-pager is-active assisto nginx postgresql@16-main redis-server coturn assisto-tracker assisto-photo-worker; df -h / | tail -1; free -m | head -2
>    ```
>    সব `active`, ডিস্ক < ৮০%, এটাই OK।
> 3. **সদ্য deploy-র পর ভাঙলে** → "রানবুক ২: rollback"। বিজ্ঞাপন নিয়ে সমস্যা হলে → "রানবুক ১১: বিজ্ঞাপন বন্ধ"।
>
> **কখনো না:** পুরনো Asalify সার্ভার `65.2.155.10` ছোঁবেন না · পুরনো ডোমেইন `assisto.asalify.com` ব্যবহার করবেন না ·
> লাইভ সার্ভারে `migration/restore.sh` চালাবেন না (লাইভ ডেটাবেস মুছে ফেলে, নিচে দেখুন) · Play production-এ স্ক্রিপ্ট দিয়ে কিছু পাঠাবেন না।
>
> **যোগাযোগ (মালিক পূরণ করবেন):** সার্ভার = AWS EC2 (ap-south-1, Mumbai) · ডোমেইন = Namecheap · Play Console · AdMob · Firebase · Cloudflare R2 · GitHub।
> প্রতিটির লগইন ইমেইল ও 2FA ফোন: ____________ (এই ফাইলে password লিখবেন না)।

---

## ১. কী কোথায় চলে (এক পাতার মানচিত্র)

| অংশ | কোথায় | বিস্তারিত |
|---|---|---|
| সার্ভার | AWS EC2 `t3.large`, ap-south-1, IP `16.4.105.173`, Ubuntu 24.04 | ২ vCPU, ~৭.৮ GB RAM, ৯৬ GB ডিস্ক। ছোট — **এখানে কখনো APK/AAB build নয়।** ফায়ারওয়াল: `ufw` + AWS Security Group (`owner_actions/aws_ports.md`) |
| ডোমেইন | `lifeassisto.com` (ওয়েবসাইট + Owner Admin), `api.lifeassisto.com` (API), `track.lifeassisto.com` | DNS: Namecheap (`dns1/dns2.registrar-servers.com`)। TLS: Let's Encrypt (certbot, nginx) |
| Web server | nginx → `/etc/nginx/sites-enabled/assisto` | `/` → gunicorn `127.0.0.1:8700`; `/dl/` → `~/assisto/apk_public/`; `/static/` → `backend/staticfiles/` |
| Backend | Django, `~/assisto/backend`, venv `~/assisto/.venv` (Python 3.12) | systemd `assisto` (gunicorn ৩ worker)। env: `backend/.env` (systemd EnvironmentFile) + `~/.assisto_secrets.env` |
| অন্য সার্ভিস | `assisto-tracker` (গাড়ির GPS, TCP 5023), `assisto-photo-worker`, `coturn` (কল রিলে, 3478/5349), `postgresql@16-main` (DB `assisto`), `redis-server` | |
| অ্যাপ | Flutter, `app/` · package `com.assisto.assisto` | "Assisto Test" staging = `com.assisto.assisto.staging` (এখন বন্ধ, শুধু হাতে চালানো যায়) |
| Build | শুধু GitHub Actions (GitHub-hosted runner) | `.github/workflows/` — নিচে §৫ |
| Play | Production **10378** (এতে কুরআন খোলে না) · Internal + Closed (Alpha) **10413** (১৬ Dec — শেষ বিল্ড, কুরআন ঠিক, Assisto Share অ্যাপ অংশসহ) | যাচাই: `cd ~/assisto && .venv/bin/python bin/play_status.py` (শুধু পড়ে) |
| ব্যাকআপ | `~/assisto_migration_backups/` (শেষ ৭টি) + Cloudflare R2 | প্রতি রাতে 02:15 UTC (08:15 ঢাকা) |
| সার্ভার-শুধু স্ক্রিপ্ট | `~/assisto/bin/` (**git-এ নেই**, `.gitignore`-এ) · `~/release_ready/` | Play upload, website APK, disk guard, arb_apply ইত্যাদি |
| মালিকের ফাইল | `owner_actions/STATUS_FOR_OWNER.md`, `REMAINING_WORK_BN.md`, `QUALITY_BOARD_BN.md` | মান-নিয়ম: repo-র `CLAUDE.md` |

---

## ২. নিয়মিত পরীক্ষা (১০ মিনিট)

**প্রতিদিন (৩ মিনিট)**
| কী দেখবেন | কোথায় | OK মানে |
|---|---|---|
| API বেঁচে আছে | `https://api.lifeassisto.com/api/v1/health` | `"status":"ok"` |
| সিস্টেম স্বাস্থ্য | `https://lifeassisto.com/owner/system` | সব সবুজ; ops_watch-এর কোনো লাল সতর্কতা নেই |
| মেইল/পুশ | মালিকের ইমেইল ও ফোন | ops_watch বা GitHub "uptime" থেকে কোনো ব্যর্থতার বার্তা নেই |
| Play | Play Console → Assisto → Android vitals | crash ও ANR হার লাল সীমার নিচে; নতুন ১–২ তারা রিভিউ পড়ুন |

**প্রতি সপ্তাহ (৫ মিনিট, সার্ভারে)**
```bash
ls -lt ~/assisto_migration_backups | head -4          # আজকের ব্যাকআপ আছে, ~২০ MB+
grep -E 'DONE|OFFSITE' ~/assisto/backend/logs/backup.log | tail -2   # "OFFSITE: uploaded to ..." থাকতে হবে
df -h / | tail -1                                     # ব্যবহার < ৭০% ভালো, ≥ ৮০% হলে রানবুক ৫
tail -3 ~/assisto/backend/logs/ops_watch.log          # "bad=0"
tail -3 ~/assisto/backend/logs/uptime.log             # "OK"
```
GitHub → Actions: রাতের `e2e`, `reality`, `website`, `uptime` সবুজ কিনা।

**প্রতি মাস (১০ মিনিট)**
- Restore drill নিজে চলে (মাসের ১ তারিখ 02:30 UTC)। ফল দেখুন: `cat ~/assisto/backend/logs/restore_test_last.json` → `"ok": true`।
- R2-এ ফাইল আছে কিনা: রানবুক ৩-এর শেষ অংশ।
- সার্টিফিকেট: `echo | openssl s_client -servername api.lifeassisto.com -connect api.lifeassisto.com:443 2>/dev/null | openssl x509 -noout -enddate` → ৩০ দিনের বেশি বাকি (এখন: 18 Jan 2027, নিজে নবায়ন হয়)।
- ডোমেইন নবায়ন তারিখ Namecheap-এ; AWS বিল; Play/AdMob নীতি-বার্তা (Policy status / Inbox)।
- `sudo apt list --upgradable` — নিরাপত্তা আপডেট থাকলে শান্ত সময়ে `sudo apt upgrade` তারপর রানবুক ৪-এর চেক।

---

## ৩. রানবুক (কপি-পেস্ট)

সব কমান্ড সার্ভারে `ubuntu` ইউজার হিসেবে (`ssh ubuntu@16.4.105.173`)। `sudo` পাসওয়ার্ড ছাড়া চলে।

### রানবুক ১ — Backend deploy
শর্ত: যে কমিট deploy করবেন তার CI (`checks`) সবুজ, আর সেটা `main`-এ আছে।
```bash
cd ~/assisto
bash migration/backup.sh                       # ১) আগে ব্যাকআপ — শেষ লাইন "OFFSITE: uploaded to ..."
git rev-parse --short HEAD > ~/last_deploy_sha # ২) এখনকার কমিট লিখে রাখুন (rollback-এর জন্য)
git fetch && git checkout -B main origin/main  # ৩) নতুন কোড
.venv/bin/pip install -q -r backend/requirements.txt
cd backend
../.venv/bin/python manage.py check            # ৪) "System check identified no issues"
../.venv/bin/python manage.py migrate --plan | tail -5   # কোন migration চলবে দেখুন
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart assisto                 # ৫) restart
# tracker/photo কোড বদলালে: sudo systemctl restart assisto-tracker assisto-photo-worker
sleep 5; curl -s https://api.lifeassisto.com/api/v1/health   # ৬) {"status":"ok",...}
bash ~/assisto/migration/smoke_test.sh https://api.lifeassisto.com   # সব PASS (exit 0)
```
নতুন cron/সার্ভিস যোগ হলে কমিটের বার্তা বা `.phaseB/proposals/` দেখুন; `/etc/cron.d/assisto-app`-এ হাতে যোগ করুন।

### রানবুক ২ — Rollback (আগের কমিট + DB ব্যাকআপ)
**ক) শুধু কোড ফেরত (প্রথমে এটাই চেষ্টা করুন — কোনো ডেটা হারায় না):**
```bash
cd ~/assisto
PREV=$(cat ~/last_deploy_sha)                  # না থাকলে: git log --oneline -10 থেকে বেছে নিন
ls backend/core/migrations | grep -E '^[0-9]{4}_' | sort | tail -5   # নতুন migration এসেছিল কি?
# নতুন migration থাকলে আগে সেটা উল্টান (আগের কোড চলাকালীন নয়, এখনই):
#   cd backend && ../.venv/bin/python manage.py migrate core <আগের_migration_নাম> && cd ..
git checkout -B main "$PREV"
sudo systemctl restart assisto
curl -s https://api.lifeassisto.com/api/v1/health
```
মনে রাখবেন: পরের `git checkout -B main origin/main` আবার নতুন কোড আনবে — আগে `main`-এ ঠিক করা কমিট push করুন।

**খ) ডেটাবেস ফেরত (শুধু ডেটা নষ্ট হলে; ব্যাকআপের পরের সব নতুন ডেটা হারাবে):**
```bash
sudo systemctl stop cron assisto assisto-tracker assisto-photo-worker   # DB-র সব সংযোগ বন্ধ
sudo -u postgres psql -c "select pg_terminate_backend(pid) from pg_stat_activity where datname='assisto' and pid<>pg_backend_pid();"
B=$(ls -1t ~/assisto_migration_backups/assisto_backup_*.tar.gz.enc | head -1); echo "$B"
D=$(mktemp -d); chmod 700 "$D"
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass file:$HOME/.assisto_backup_pass -in "$B" \
  | tar -C "$D" -xzf - --wildcards '*db.sql.gz' '*MANIFEST.txt'
cat "$D"/MANIFEST.txt                          # git_head = ওই সময়ের কোড
sudo -u postgres psql -c 'ALTER DATABASE assisto RENAME TO assisto_broken;'   # পুরনোটা মুছবেন না, রেখে দিন
sudo -u postgres createdb -O assisto assisto
set -a; source ~/.assisto_secrets.env; set +a     # DB পাসওয়ার্ড লোড (দেখায় না)
gunzip -c "$D"/db.sql.gz | PGPASSWORD="$DB_PASSWORD" psql -h 127.0.0.1 -U "${DB_USER:-assisto}" -d assisto -q
rm -rf "$D"; sudo systemctl start assisto assisto-tracker assisto-photo-worker cron
curl -s https://api.lifeassisto.com/api/v1/health
```
সব ঠিক থাকলে কয়েক দিন পর: `sudo -u postgres dropdb assisto_broken`।

### রানবুক ৩ — Restore drill (লাইভ কিছু না ছুঁয়ে)
**সহজ পথ (স্ক্রিপ্ট, মাসে নিজেও চলে):**
```bash
bash ~/assisto/migration/restore_test.sh       # শেষ লাইন "RESULT: PASS — ..."
```
এটা সবচেয়ে নতুন ব্যাকআপ `assisto_restore_test_<সময়>` নামের ফেলে-দেওয়া DB-তে লোড করে, টেবিল গুনে লাইভের সাথে মেলায়, তারপর DB মুছে দেয়।

**হাতে (বুঝতে চাইলে):**
```bash
B=$(ls -1t ~/assisto_migration_backups/assisto_backup_*.tar.gz.enc | head -1)
D=$(mktemp -d); chmod 700 "$D"
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass file:$HOME/.assisto_backup_pass -in "$B" \
  | tar -C "$D" -xzf - --wildcards '*db.sql.gz' '*MANIFEST.txt'
sudo -u postgres createdb drill_tmp
gunzip -c "$D"/db.sql.gz | sudo -u postgres psql -q -d drill_tmp
sudo -u postgres psql -d drill_tmp -Atc 'select count(*) from core_user'   # ব্যাকআপের ইউজার
sudo -u postgres psql -d assisto   -Atc 'select count(*) from core_user'   # লাইভ (কাছাকাছি হবে)
sudo -u postgres dropdb drill_tmp; rm -rf "$D"
```
**R2 (অফ-সাইট) থেকে নামানো:**
```bash
set -a; source ~/.assisto_offsite.env; set +a      # মান দেখায় না
rclone lsf "$OFFSITE_PATH/" | tail -4               # প্রতি রাতের ফাইল তালিকা
rclone copy "$OFFSITE_PATH/<ফাইলের_নাম>" /tmp/r2test/
```
⚠️ **`migration/restore.sh` লাইভ সার্ভারে চালাবেন না।** ১৪ ডিসেম্বর থেকে এটা নিজেই থামে: লাইভ ডেটাবেসের নামে restore করতে চাইলে `--live` দিতে হয়, আর media খুলতে `--with-media` লাগে। এটা শুধু নতুন সার্ভার বানানোর জন্য: `migration/README.md` → `provision.sh` → `restore.sh <bundle> --live --with-media` → `smoke_test.sh`। মহড়ার জন্য: `restore.sh <bundle> --into-db assisto_restore_check`, কাজ শেষে ওই DB মুছে দিন। প্রতিটি রাতের ব্যাকআপে এখন সার্ভার-স্ক্রিপ্টও (`bin/`, `~/release_ready`) থাকে: `server_scripts.tar.gz`।
পাসফ্রেজ ছাড়া ব্যাকআপ খোলা যায় না: এটা আছে `~/.assisto_backup_pass`-এ — **সার্ভারের বাইরে কাগজে/পাসওয়ার্ড-ম্যানেজারে আলাদা কপি রাখুন।**

### রানবুক ৪ — সার্ভার বন্ধ / সাইট খুলছে না
```bash
systemctl --no-pager status assisto | head -15
journalctl -u assisto -n 80 --no-pager            # Python error খুঁজুন
sudo systemctl restart assisto                     # watchdog cron ৫ মিনিটে নিজেও করে
sudo nginx -t && sudo systemctl reload nginx
systemctl is-active postgresql@16-main redis-server coturn || sudo systemctl restart postgresql@16-main redis-server coturn
curl -s http://127.0.0.1:8700/api/v1/health        # সরাসরি gunicorn
free -m; df -h /                                   # RAM বা ডিস্ক শেষ?
```
SSH-ও না চললে: AWS Console → EC2 → ap-south-1 → instance → **Reboot**। বন্ধ থাকলে **Start**। Public IP বদলে গেলে Namecheap-এ `@`, `api`, `track`, `www` A-record নতুন IP-তে দিন (Elastic IP আছে কিনা মালিক নিশ্চিত করুন)।

### রানবুক ৫ — ডিস্ক ভরা
```bash
df -h /; sudo du -xh --max-depth=1 /home/ubuntu 2>/dev/null | sort -h | tail -12
bash ~/assisto/bin/disk_guard.sh                   # নিরাপদ পরিষ্কার (DB/media/backup ছোঁয় না)
sudo journalctl --vacuum-size=300M
ls -dt ~/release_ready/build* | tail -n +4         # পুরনো build ফোল্ডার — দেখে মুছুন
```
**কখনো মুছবেন না:** `backend/media`, `backend/private`, `~/assisto_migration_backups` (নতুনতম ৩টি), `~/owner_private`, Postgres ফোল্ডার। ব্যাকআপ ৮ GB-র কম খালি থাকলে চলে না। স্থায়ী সমাধান: AWS-এ EBS volume বড় করা → `sudo growpart /dev/nvme0n1 1 && sudo resize2fs /dev/nvme0n1p1` (আগে `lsblk` দেখে নাম মিলিয়ে নিন)।

### রানবুক ৬ — সার্টিফিকেট মেয়াদ
নবায়ন নিজে হয় (`certbot.timer`, দিনে ২ বার)। দুটি সার্ট: `lifeassisto.com` (api, track, www সহ) আর `turn.lifeassisto.com` (coturn; deploy-hook `coturn-tls.sh`)।
```bash
sudo certbot certificates                          # মেয়াদ দেখুন
sudo certbot renew --dry-run                       # পরীক্ষা
sudo certbot renew && sudo systemctl reload nginx  # এখনই নবায়ন
```
ব্যর্থ হলে প্রায়ই কারণ: পোর্ট 80 বন্ধ (ufw/AWS Security Group) বা DNS ভুল। GitHub `uptime` ১৪ দিনের কম বাকি থাকলে মেইল পাঠায়।

### রানবুক ৭ — নতুন অ্যাপ ভার্সন build (CI) ও testing-এ upload
1. কোড `main`-এ গেলে (`app/**` বদলালে) `android.yml` ("Build Assisto APK") নিজে চলে। হাতে: `~/assisto/bin/gh workflow run android.yml --ref main -R ArifSarkar247/assisto`
2. versionCode = **10000 + run number** (run 386 → 10386, নাম 1.0.386)। AAB = artifact `assisto-aab`।
3. শেষ হলে `release_gate.yml` নিজে চলে (smoke API 28/33 + e2e, ~৪০ মিনিট) আর কমিটে `release-gate` status লেখে।
   ```bash
   cd ~/assisto
   bin/gh run list -R ArifSarkar247/assisto --workflow=android.yml -L 3       # APK run id + run number
   bin/gh run list -R ArifSarkar247/assisto --workflow=release_gate.yml -L 3  # gate run id
   ```
4. Upload (গেট সবুজ হলেই; শুধু internal + closed "Alpha", production কখনো না):
   ```bash
   N=387; APKRUN=<android run id>; GATE=<gate run id>; SHA=<পুরো commit sha>
   cp ~/release_ready/notes_en_default.txt ~/release_ready/build$N/notes_en.txt 2>/dev/null || true   # বা নিজের release note
   sed -e "s/__N__/$N/g" -e "s/__GATE__/$GATE/g" -e "s/__SHA__/$SHA/g" -e "s/__APKRUN__/$APKRUN/g" \
       ~/release_ready/auto_upload_template.sh > ~/release_ready/auto_upload_$N.sh
   nohup bash ~/release_ready/auto_upload_$N.sh >/dev/null 2>&1 &
   tail -f ~/release_ready/auto_upload_$N.log      # শেষে "RESULT=PLAY_UPLOAD=ok tracks=internal+alpha versionCode=10387"
   ```
   স্ক্রিপ্টটি গেট না সবুজ হলে, screen-share permission থাকলে বা native symbols না থাকলে **নিজেই থেমে যায় (held)**।
5. **স্ক্রিপ্ট ছাড়া (হাতে):** GitHub → Actions → সেই run → Artifacts → `assisto-aab` নামান → Play Console → Test and release → Testing → Internal testing → Create new release → AAB আপলোড → Save → Review → Rollout। Closed testing → Alpha-তেও একই।
6. Play-তে declaration (Data safety, FGS, ads) কখনো স্বয়ংক্রিয়ভাবে জমা হয় না — মালিক নিজে (`owner_actions/PLAY_DECLARATIONS_BN.md`)।

### রানবুক ৮ — Production-এ তোলা (শুধু মালিক, Play Console-এ)
1. Closed testing-এর build নিজের ফোনে কয়েক দিন চালিয়ে দেখুন; Android vitals-এ crash না বাড়লে এগোন।
2. Play Console → Assisto → Test and release → Testing → Closed testing → **Alpha** → রিলিজের পাশে **Promote release → Production**।
   (বা Production → Create new release → **Add from library** → versionCode বাছুন।)
3. Release notes দেখুন → Next → **Staged rollout** ১০–২০% দিয়ে শুরু করুন → Save → Send for review।
4. ১–২ দিন vitals ঠিক থাকলে Production → Releases → rollout % বাড়ান → ১০০%। সমস্যা হলে **Halt rollout**।
5. তারপর ওয়েবসাইট APK হালনাগাদ (রানবুক ১২)।

### রানবুক ৯ — Secret বদলানো (rotate)
| কোথায় | কীভাবে |
|---|---|
| সার্ভারের `~/.assisto_secrets.env` | `python3 ~/assisto/deploy/ops/set-secret NAME` (লুকানো ইনপুট, দুবার; নিজে restart করে)। সাবধান: একই নাম `backend/.env`-এ থাকলে সেটাই জেতে — তখন `sudo nano ~/assisto/backend/.env` দিয়ে বদলে `sudo systemctl restart assisto` |
| GitHub repo secret | `~/assisto/bin/gh secret set NAME -R ArifSarkar247/assisto` (লুকানো ইনপুট) |
| Play service account | Google Cloud Console → IAM → Service accounts → নতুন JSON key → সার্ভারে `~/owner_private/play_service_account.json` (chmod 600) → পুরনো key Delete → `bin/play_status.py` দিয়ে যাচাই |
| Firebase push (FCM) | একইভাবে নতুন key → `~/.assisto_firebase_sa.json` (chmod 600) → `sudo systemctl restart assisto` |
| R2 অফ-সাইট | Cloudflare-এ নতুন R2 API token → `bash ~/assisto/migration/set_offsite_keys.sh` → পরের দিন backup.log-এ "OFFSITE: uploaded" |
| Owner Admin Integrations (SMS, AdMob, courier…) | `https://lifeassisto.com/owner/integrations` → নতুন মান → Save → Test |
⚠️ **`INTEGRATIONS_FERNET_KEY` বদলাবেন না** — বদলালে Integrations-এ সংরক্ষিত সব key আর পড়া যাবে না। `DJANGO_SECRET_KEY` বদলালে ব্যবহারকারীদের সেশন/টোকেন বাতিল হতে পারে — শুধু ফাঁস হলে।

### রানবুক ১০ — Play tester যোগ/বাদ
- Play Console → Assisto → Test and release → Testing → **Closed testing → Alpha → Testers** → ইমেইল তালিকায় Gmail যোগ/বাদ → Save। Internal testing → Testers-এও একই।
- Tester-কে লিংক দিন: `https://play.google.com/apps/testing/com.assisto.assisto` → Become a tester → Play Store-এ Update।
- Tester-এর ফোনে সবসময় **পরীক্ষার বিজ্ঞাপন** দেখাতে: `https://lifeassisto.com/owner/integrations` → AdMob → "Ad test phones"-এ ফোন নম্বর যোগ → Save। (মালিক/স্টাফ অ্যাকাউন্ট নিজেই test ad পায়।)

### রানবুক ১১ — জরুরি অবস্থায় বিজ্ঞাপন বন্ধ
**সহজ:** `https://lifeassisto.com/owner/ads` → **"Serve REAL AdMob unit ids"** (`admob_real_ids`) টিক তুলে দিন → Save। সাথে সাথে সবাই Google-এর test ad পাবে (আয় শূন্য, নীতি-ঝুঁকিও শূন্য)। নির্দিষ্ট ধরন বন্ধ: একই পাতায় `place_app_open`, `place_banner`, `place_interstitial`, `place_rewarded`।
**Owner Admin না খুললে (সার্ভারে):**
```bash
cd ~/assisto/backend && ../.venv/bin/python manage.py shell -c "
from core import billing; r=billing.get_config(); r.data.setdefault('ad_rewards',{})['admob_real_ids']=False
r.save(update_fields=['data','updated_at']); print('admob_real_ids =', billing.cfg()['ad_rewards']['admob_real_ids'])"
sudo systemctl restart assisto
```
নিয়ম (অ্যাপের `app/lib/safety/ad_block_context.dart` আর সার্ভার মিলে): শুধু ফ্রি ব্যবহারকারী; **কখনো নয়:** SOS, নিরাপত্তা/Safe Journey, কল, শিশু, কুরআন, রক্তদাতা, Family Care; পেইড প্ল্যানে শূন্য। `https://lifeassisto.com/app-ads.txt` সাইট থেকে দেয় (200 হতে হবে)। real ids চালু ১৪ Dec থেকে।

### রানবুক ১২ — ওয়েবসাইট APK লিংক
লিংক: `https://lifeassisto.com/dl/play/assisto-play.apk` (ফাইল: `~/assisto/apk_public/play/assisto-play.apk`)। এটা Play-এর সই-করা universal APK, তাই পরে Play থেকে আপডেট নেয়।
```bash
cd ~/assisto && .venv/bin/python bin/play_signed_apk.py 10378   # সাধারণত production-এর versionCode
curl -sI https://lifeassisto.com/dl/play/assisto-play.apk | head -1   # HTTP 200
```
Play upload-এর পর কয়েক মিনিট লাগে; `PLAY_APK=not_ready` হলে ২০ মিনিট পর আবার চালান। স্ক্রিপ্ট সার্টিফিকেট মিলিয়ে নেয়; Play-এ কিছু বদলায় না।

---

### রানবুক ১৩ — Assisto Share (১৬ Dec)
- Webhook: `https://api.lifeassisto.com/api/integrations/share/{vip|public|admin}` — HMAC-SHA256 ("timestamp.body"), ৩০০ সেকেন্ড, ডুপ্লিকেট DB-তে আটকায়, চ্যানেল কখনো মেশে না। কোড: `backend/core/share.py`, `views_share.py`; চুক্তি: `docs/share_contract.md`।
- Key: `~/.assisto_share.env` (chmod 600) — শুধু `bash ~/assisto/migration/set_share_keys.sh` দিয়ে; রাতের ব্যাকআপে এনক্রিপ্ট হয়ে থাকে। Key বদলালে `sudo systemctl restart assisto`।
- গ্রুপ/বট: `manage.py share_setup --owner 3` (বারবার চালানো নিরাপদ)। কাজের লুপ `share_tick` চলে `minute_jobs`-এর ভিতরে (VIP মেয়াদ, মনে করানো, সিদ্ধান্ত পাঠানো)।
- সুইচ: Owner Admin → Assisto Share (বন্ধ থাকলে যাচাই + লগ হয়, পোস্ট হয় না)।

## ৪. অ্যাকাউন্ট ও ভেন্ডর (key কোথায় — মান নয়)

| সেবা | কাজ | key/অ্যাক্সেস কোথায় |
|---|---|---|
| Google Play Console | অ্যাপ প্রকাশ, tester, vitals | মালিকের Google অ্যাকাউন্ট। API: `~/owner_private/play_service_account.json`। App signing key Google-এর কাছে (Play App Signing); **upload key** = GitHub secret `ANDROID_KEYSTORE_*` (`owner_actions/PLAY_APP_SIGNING.md`) |
| AdMob | বিজ্ঞাপন আয় | মালিকের Google অ্যাকাউন্ট; unit id ও test phone: Owner Admin → Integrations → AdMob / Ads; `ADMOB_PUBLISHER_ID` সার্ভার env-এ |
| Firebase | পুশ (FCM), Test Lab, App Distribution | সার্ভার: `~/.assisto_firebase_sa.json`; অ্যাপ: GitHub secret `GOOGLE_SERVICES_JSON_B64`; Test Lab: `GCP_TESTLAB_SA` (**এখনো দেওয়া হয়নি**) |
| Cloudflare R2 | অফ-সাইট ব্যাকআপ (bucket `assisto-backups` ডিফল্ট) | `~/.assisto_offsite.env` (`set_offsite_keys.sh` দিয়ে বসানো, ১৪ Dec) |
| GitHub | কোড + CI | মালিকের অ্যাকাউন্ট `ArifSarkar247`; সার্ভারের `gh` লগইন `~/assisto/bin/gh` (`bin/gh auth status`) |
| AWS | সার্ভার (EC2, ap-south-1) | মালিকের AWS অ্যাকাউন্ট; SSH key মালিকের কম্পিউটারে |
| Namecheap | ডোমেইন + DNS | মালিকের Namecheap অ্যাকাউন্ট |
| Let's Encrypt | TLS | `/etc/letsencrypt/` (certbot নিজে চালায়) |
| AI provider | AI চ্যাট/উত্তর | ডিফল্ট `AI_PROVIDER=anthropic`; key `ANTHROPIC_API_KEY` / `AI_API_KEY` সার্ভারের env ফাইলে (`backend/.env` বা `~/.assisto_secrets.env`); খরচ-সীমা `AI_DAILY_BUDGET_USD` |
| SMS gateway | OTP | **এখনো যুক্ত নয়** — তাই "শুধু পাসওয়ার্ডে সাইন-আপ" চালু। যুক্ত হবে Owner Admin → Integrations → SMS Gateway (`owner_actions/SMS_GATEWAY_NEEDS.md`) |
| HalalAdz | বিজ্ঞাপন-প্রকাশক কমিউনিটি + Help বট | `HALALADZ_SHARED_SECRET`, `HALALADZ_SUPPORT_SECRET` সার্ভার env-এ |
| ইমেইল (SMTP), পেমেন্ট, কুরিয়ার, Imou | বিভিন্ন ফিচার | Owner Admin → Integrations (DB-তে এনক্রিপ্টেড; চাবি `INTEGRATIONS_FERNET_KEY`) |

**GitHub secrets (নাম):** সেট আছে — `ANDROID_KEYSTORE_B64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `GOOGLE_SERVICES_JSON_B64`, `MAPS_ANDROID_KEY`, `STAGING_KEYSTORE_B64`, `STAGING_KEYSTORE_PASSWORD`, `CALL_PROOF_A_PHONE/PASSWORD`, `CALL_PROOF_B_PHONE/PASSWORD`।
workflow চায় কিন্তু **সেট নেই** — `PLAY_UPLOAD_KEYSTORE_B64/PASSWORD`, `PLAY_UPLOAD_KEY_ALIAS/PASSWORD` (না থাকলে AAB `ANDROID_KEYSTORE_*` দিয়ে সই হয় — এটাই এখন চলছে), `KEY_BACKUP_PASSPHRASE`, `GCP_TESTLAB_SA`, `FIREBASE_APPDIST_SA_JSON`, `FIREBASE_STAGING_APP_ID`, `STAGING_GOOGLE_SERVICES_JSON`, `TURN_STATIC_SECRET`, `TURN_PROBE_USER/PASS`, `CALL_PROOF_A_MEMBER_ID`, `WW_REAL_CLIPS_URL/SHA256`, `CCTV_OWNER_CLIPS_URL`।
**সার্ভার env (নাম):** `DJANGO_SECRET_KEY`, `DB_NAME/USER/PASSWORD/HOST/PORT`, `INTEGRATIONS_FERNET_KEY`, `ANTHROPIC_API_KEY`/`AI_API_KEY`, `AI_PROVIDER`, `TURN_STATIC_SECRET` ও `TURN_*`, `HALALADZ_*`, `ADMOB_PUBLISHER_ID`, `FCM_SERVICE_ACCOUNT_FILE`, `OPS_DEADMAN_URL` (ঐচ্ছিক), `PLAY_REVIEWER_PHONE`, `ASSISTO_OWNER_PHONES`। ফাইল: `backend/.env` ও `~/.assisto_secrets.env` (দুটোই chmod 600; ব্যাকআপে `secrets.env` এনক্রিপ্টেড থাকে)।

**⚠️ Keystore:** upload keystore এখন **শুধু GitHub secrets-এ**। `KEY_BACKUP_PASSPHRASE` সেট করে `keystore-backup.yml` (Actions → "Keystore backup" → Run) চালিয়ে এনক্রিপ্টেড কপি নিজের কাছে রাখুন। হারালে Play Console → App integrity → "Request upload key reset" করা যায় (Play App Signing আছে বলে অ্যাপ হারায় না, কিন্তু কয়েক দিন লাগে)।

**Owner Admin** (`https://lifeassisto.com/owner/`, superuser লগইন): `features` (feature flags), `ads` (admob_real_ids ও placement), `integrations`, `managed-profiles`, `system` (ops-watch স্বাস্থ্য)।
**HalalAdz:** অফিশিয়াল কমিউনিটি **#2**। মালিক (user **3**) সবসময় লুকানো পূর্ণ অ্যাডমিন — **কখনো সরাবেন না**; মালিকানা/অ্যাডমিন/সদস্য বদলের আগে মালিককে জিজ্ঞেস করুন। বট:
```bash
cd ~/assisto/backend && ../.venv/bin/python manage.py halaladz_bot --status
../.venv/bin/python manage.py halaladz_bot --ask "পরীক্ষার প্রশ্ন"     # সবসময় test চিহ্নিত
```
`--poll` প্রতি ১০ মিনিটে crontab-এ চলে। স্পেক: `owner_actions/HALALADZ_INTEGRATION_BN.md` (সার্ভারে `~/assisto/docs/halaladz-support-api.md` — git-এ নেই)।

---

## ৫. নতুন ডেভেলপার শুরু করবেন যেভাবে

```bash
git clone https://github.com/ArifSarkar247/assisto.git && cd assisto
# Flutter 3.50.0 (tools/ci/flutter_version.txt), Java 17, Python 3.12, PostgreSQL 16 (লোকাল টেস্টে লাগে না)
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
cd backend
export INTEGRATIONS_FERNET_KEY=$(../.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
../.venv/bin/python manage.py makemigrations --check --dry-run --settings=assisto_backend.settings_test
../.venv/bin/python manage.py test core crm web --settings=assisto_backend.settings_test --parallel 4 --noinput
cd ../app && flutter pub get && flutter gen-l10n && flutter analyze && flutter test
```
- **সার্ভারে কখনো পুরো `flutter test` বা APK build নয়** (RAM কম; একবার OOM-এ সব বন্ধ হয়েছিল)। পুরো টেস্ট CI-তে।
- **Branch নিয়ম:** কাজ `ci/<নাম>` শাখায় push করুন → `checks.yml` সেই diff-এর টেস্ট চালায়; integration build `ci/b<সংখ্যা>` সব চালায়। সবুজ হলে তবেই `main`। **force push নিষেধ**; reject হলে `git pull --rebase` একবার। শুধু-ডক কমিটের বার্তার শেষে `[skip ci]`।
- **প্রতিটি push-এর আগে gitleaks:** `gitleaks git --log-opts="-1" --no-banner --redact` → exit 0 হতে হবে (ভুয়া মিল `.gitleaksignore`-এ)। Repo PUBLIC — কোনো key, `.env`, `google-services.json` commit নয়।
- **লাইভ ফোল্ডার `/home/ubuntu/assisto`-এ git কাজ নয়** (deploy ছাড়া) — আলাদা worktree: `git -C ~/wt/admin worktree add ~/wt/<নাম> origin/main -b <শাখা>`।
- **স্ট্রিং/ARB:** `app/lib/l10n/app_{en,bn}.arb` সরাসরি বদলাবেন না। নতুন key রাখুন `app/up_<এলাকা>_arb.json`-এ (`{"en": {...}, "bn": {...}}`, দুই ভাষাতেই, আসল বাংলা)। মেলাতে: `python3 ~/assisto/bin/arb_apply.py --app app app/up_<এলাকা>_arb.json` তারপর `flutter gen-l10n`; `python3 ~/assisto/bin/lang_gate.py app` পরিষ্কার থাকতে হবে (Dart-এ l10n-এর বাইরে বাংলা অক্ষর নিষেধ)। পুরনো প্রস্তাব-ফাইল আছে `.phaseB/*_arb.json`-এ।
- **Manifest/Gradle/pubspec/MainActivity** সরাসরি নয়: diff লিখুন `.phaseB/proposals/<নাম>.md`-এ; CI-তে API 33 launch smoke সবুজ হলে প্রয়োগ। Migration: একটি ফাইল `00NN_<এলাকা>_<কী>.py`।
- Home স্ক্রিনের layout বদলানো নিষেধ (মালিকের নিয়ম)। সব ফিচার দেখা যায় — কিছু লুকানো নয়। নিয়মাবলি: `CLAUDE.md`, `.phaseB/AGENT_BRIEF.md`।

---

## ৬. বাকি কাজ

পুরো তালিকা: `owner_actions/REMAINING_WORK_BN.md` (P0/P1/P2 + মালিকের ১৬টি কাজ)। মান-বোর্ড: `owner_actions/QUALITY_BOARD_BN.md` (৬১ সারি, এখনো কোনোটি ৯ নয়)। শীর্ষ ৫:
1. **closed testing-এর সর্বশেষ বিল্ড (এখন 10413) production-এ তোলা** — মালিকের সিদ্ধান্ত (রানবুক ৮)। production-এর 10378-এ Android-এ কুরআন খোলে না (assets `.txt.gz` নামে খোঁজে, build-এ থাকে `.txt`); 10395-এ ঠিক (`app/lib/quran/quran_asset.dart`)।
2. **SMS gateway যুক্ত করা** — তারপর `auth_password_only_signup` বন্ধ করে OTP চালু (নিরাপত্তা)।
3. **`GCP_TESTLAB_SA` secret** — আসল-ফোন প্রমাণ (Test Lab) ছাড়া বোর্ডের কোনো সারি ৮-এর ওপরে ওঠে না।
4. **আসল AdMob বিজ্ঞাপন — প্রথম ৭২ ঘণ্টা পাহারা** (১৪ Dec থেকে): crash হার, AdMob নীতি-সতর্কতা, নিষিদ্ধ স্ক্রিনে বিজ্ঞাপন নেই।
5. **আসল-ফোন পরীক্ষা:** চুরি-রোধ (দুই ফোন), নেট-ছাড়া SOS, Xiaomi/vivo লক-স্ক্রিনে কল রিং, CCTV রাতের ক্লিপ।
6. **Assisto Share চালু করা** — রানবুক ১৩ ও STATUS-এর ৭টি ধাপ (key স্ক্রিপ্ট → `share_setup` আবার → VIP দাম → test event → সুইচ চালু)। সুইচ এখন বন্ধ।
7. **সতর্কবার্তা আপনার কাছে পৌঁছানো** — `OWNER_ALERT_EMAIL` (আসল ইমেইল) ও `OPS_DEADMAN_URL` (healthchecks.io); §৭ দেখুন। এখন শুধু পুশ পৌঁছায়, আর পুরো সার্ভার বন্ধ হলে বাইরে থেকে কেউ জানায় না।

**সার্ভারের সুইচ — এখন বন্ধ, মালিকের সিদ্ধান্ত (১৫ Dec):**
- `MAP_TILE_URL` (env) সেট নেই → হারানো ফোন, গাড়ি ট্র্যাকিং, Safe Journey-র মানচিত্রে রাস্তা নেই, শুধু গ্রিড। টাইল সেবার key set-secret দিয়ে দিন।
- ফিচার-ফ্ল্যাগ `food_calories` বন্ধ (খাবারের ছবি→ক্যালরি)। Owner Admin → Feature flags থেকে চালু করা যায়।
- Pricing `photo_studio.realesrgan_allowed` বন্ধ (মডেলের লাইসেন্স অস্পষ্ট) → ফটো স্টুডিওর Upscale ও সাদা ব্যাকগ্রাউন্ড লুকানো।
- `AI_LIVE_STREAM` (env, ডিফল্ট চালু): AI চ্যাটে শব্দে শব্দে উত্তর। আটকে গেলে `AI_LIVE_STREAM=0` দিয়ে `sudo systemctl restart assisto` — আগের মতো হবে।
- ফটো কোড বদলালে `assisto-photo-worker`-ও restart করতে হয় (শুধু `assisto` নয়)।

---

## ৬ক. ১৫–১৬ ডিসেম্বর: কী লাইভ হলো, কী আপনার সিদ্ধান্ত

**সার্ভারে লাইভ (প্রতিবার আগে DB ব্যাকআপ + R2 কপি; পরে health ও লুকানো-অ্যাডমিন যাচাই):**
| এলাকা (বোর্ড সারি) | কী ঠিক হলো | প্রমাণ (CI রান) |
|---|---|---|
| AI চ্যাট (১) | ইংরেজি প্রশ্নে বাংলা শব্দ → ইংরেজি উত্তর; রোমান বাংলা → বাংলা; Continue আগের লাইন আর পুনরাবৃত্তি করে না | e2e start+aichat 49639989188 |
| গ্রুপ কল (৩) | কল লগে একটি গ্রুপ কল = একটি সারি “গ্রুপ কল · N জন”; মাইক-আগে-সংযোগ বাগ (অ্যাপ) | calls2emu gcall3 49637809348 |
| চাকরি (২৭), অদেখা দুনিয়া (৩৪) | ট্র্যাকারের সব ধাপ, ফর্মের তথ্য হারায় না, ইমেইলে আবেদন; “সব বিভাগ”, নেট ছাড়া তালিকা | 49614011667 |
| সিভি (২৮), মক ইন্টারভিউ (২৯) | কাটা/বানানো AI উত্তরে ক্রেডিট ফেরত; নতুন সিভি থেকেই PDF | 49680768191 |
| চ্যানেল (৪৮), লিংকড ফোন (৫০) | ভিউ-ওয়ান্স একবারই; প্রাইভেট চ্যানেলের তথ্য আইডি আন্দাজে বন্ধ; লিংকড ফোন (১৮ Nov-এর কাজ, এতদিন মূল কোডে ছিল না) | 49679327487 |
| প্রচার (২৩), Market (২৪) | বাতিল AI লেখায় ক্রেডিট ফেরত, AI নিজে অফার যোগ করলে বাতিল; গ্রুপ-বাই আসল দাম; যোগদাতার ফোন নম্বর আর বিক্রেতার কাছে যায় না | 49706092614 |
| সার্টিফিকেট (৩২), চ্যাট বাবল (৪৭) | শুধু পাস করলে সার্টিফিকেট; বাবল বন্ধের পর নোটিফিকেশন (অ্যাপ) | 49706924614, 49697935035 |

এই সারিগুলো ২–৩ থেকে **৫**-এ উঠেছে — শুধু এমুলেটরে প্রমাণ, তাই “আসল ফোনে কাজ করে” ৫-এ আটকে। **বোর্ড: ০/৬১ সারি ৯+।** ৯ পেতে প্রতিটির আসল ফোন / Test Lab প্রমাণ লাগবে (`GCP_TESTLAB_SA`)।

**আপনার সিদ্ধান্ত (খোলা):**
1. Production-এ কোন বিল্ড (শেষ বিল্ড 10413, ১৬ Dec) — 10378-এ কুরআন খোলে না।
2. রাতের লাইভ AI পরীক্ষা (পেইড AI) চালু করবেন কি না — AI চ্যাট ৯ পেতে লাগবে।
3. লিংকড ফোন খুলে দিলেও এনক্রিপশন কী বদলায় না — “কী বদলান” বোতাম চাই কি না।
4. Market: অর্ডারে পোস্টকারীর ফোন নম্বর বিক্রেতা দেখবে (এখন) নাকি শুধু চ্যাট।
5. মক টেস্টে সার্টিফিকেটের পাস নম্বর ৫০% (`MOCK_PASS_PCT`); কোরআন সার্টিফিকেট সার্ভারে যাচাই চাই কি না; বাংলায় “C১” না “C1”।
6. সিভি/ইন্টারভিউ AI-র টোকেন সীমা বেড়েছে (৯০০→১৮০০, ৪৫০→৯০০) — প্রতি কলে খরচ একটু বেশি।
7. চাকরি: Careerjet key; Bdjobs/Teletalk লিখিত অনুমতি। অদেখা দুনিয়া: ৬৪ জেলার জায়গা-তালিকা অনুমোদন।
8. রিমোট সাপোর্ট ও কর্পোরেট মিটিং (সারি ৬০) কখনো তৈরি হয়নি, সুইচ বন্ধ — বানাবেন নাকি বন্ধ রাখবেন; ডিজিটাল উত্তরাধিকারে নমিনির নিজের পাতা ও স্বয়ংক্রিয় ট্রিগার নেই। খেলার কার্ডের লাইসেন্সড ডেটা key (না দিলে লুকানো)।
9. শিশু অনুমোদিত দ্বিতীয় অভিভাবককে সরাতে পারে না (১৬ Dec থেকে; শুধু অভিভাবক পারেন) — নিয়মটি নিশ্চিত করুন।
10. আগের: `MAP_TILE_URL`, `food_calories`, `realesrgan_allowed`, SMS gateway, `GCP_TESTLAB_SA`, `KEY_BACKUP_PASSPHRASE`, `OPS_DEADMAN_URL`।

---

## ৭. কে ছাড়া কী নিজে চলে — যাচাই ১৬ ডিসেম্বর ২০২৬

সার্ভার: lifeassisto.com / api.lifeassisto.com (16.4.105.173), ওয়েব সার্ভার **nginx** (Caddy নেই)।
সতর্কতা কীভাবে আসে: `ops_watch` (প্রতি ৫ মিনিট) ও `uptime_check` (প্রতি ২ মিনিট) সমস্যা দেখলে মালিকের ফোনে **পুশ** + Owner Admin-এর নোটিফিকেশনে **ADMIN সারি** + ইমেইল। একবার জানায়, সমস্যা থাকলে দিনে একবার মনে করায়, ঠিক হলে "recovered" পাঠায়।

| # | কী | কখন চলে | সমস্যা হলে কীভাবে জানবেন | আজ কীভাবে পরীক্ষা হলো | ফল |
|---|---|---|---|---|---|
| ১ | SSL সার্টিফিকেট নবায়ন | `certbot.timer`, দিনে ২ বার; মেয়াদ ৩০ দিনের কম হলে নিজে নবায়ন, nginx নিজে reload, TURN-এর কপি `coturn-tls.sh` hook দিয়ে | `uptime_check`: কোনো সার্টিফিকেটের মেয়াদ ১৪ দিনের কম → পুশ। এখন তিনটিই দেখে: api, lifeassisto.com, turn:5349 | `certbot renew --dry-run` → দুটো সার্টিফিকেটই "success"। মেয়াদ: সব ১৮ জানুয়ারি ২০২৭ (৩৩ দিন বাকি; ~১৯ ডিসেম্বর নিজে নবায়ন হবে) | চলছে, প্রমাণিত |
| ২ | রাতের এনক্রিপ্টেড ব্যাকআপ + Cloudflare R2 কপি | রোজ 02:15 UTC (ঢাকা 08:15) `migration/backup.sh`; লোকালে শেষ ৭টি থাকে | ব্যাকআপ বা R2 upload ব্যর্থ → ops_watch পুশ। **নতুন:** প্রতি ঘণ্টায় `offsite_check` R2-এর তালিকা পড়ে (শুধু পড়ে, কিছু মোছে না); সবচেয়ে নতুন কপি ২৬ ঘণ্টার বেশি পুরনো, ফাঁকা, `.sha256` নেই বা সাইজ মেলে না → পুশ | আসল R2 পড়া হলো: ১৯টি কপি, নতুনটি ১.৪ ঘণ্টা আগের → OK। "পুরনো কপি" নকল করা হলো (সীমা ০.০১ ঘণ্টা) → BAD। আসল সতর্কতার পথ দিয়ে একটি **"TEST ONLY"** পুশ আপনার ফোনে পাঠানো হলো (FCM গ্রহণ করেছে), দ্বিতীয়বার পাঠায়নি (duplicate বন্ধ) | প্রমাণিত; প্রতি ঘণ্টার চেক ১৬ Dec ইনস্টল ও চালিয়ে দেখা (২০টি কপি, নতুনটি মিনিট খানেক পুরনো → OK) |
| ৩ | নিরাপদ ডিস্ক পরিষ্কার | প্রতি ঘণ্টায় :20, `bin/disk_guard_daily.sh` | ডিস্ক ≥ ৮০% (Owner Admin-এ বদলানো যায়) → পুশ, ৬ ঘণ্টায় একবারের বেশি নয়; ফাঁকা জায়গা ৫ GB-এর কম → uptime সতর্কতা; ৭০%-এর বেশি → `logs/disk_warn.txt` | স্ক্রিপ্টের একটি "dry-run" কপি চালানো হলো (কিছু মোছেনি): এখন মোছার মতো কিছু নেই, ডিস্ক ৬৬%, ৩৪ GB ফাঁকা। কোড পড়ে নিশ্চিত: DB, ব্যাকআপ, `backend/media`, `owner_private`, `~/release_ready` কখনো ছোঁয় না। ৮০%-সীমা নকল করে (৫০%) সতর্কতা একবারই বেরোল | প্রমাণিত |
| ৪ | Uptime + অ্যাপ crash সতর্কতা | `uptime_check` প্রতি ২ মিনিট; `ops_watch` প্রতি ৫ মিনিট | পরপর ২ বার API/সার্ভার ব্যর্থ → "Assisto DOWN" পুশ, ঠিক হলে "recovered"। **নতুন:** নতুন ধরনের অ্যাপ crash (আগে কখনো দেখা যায়নি) ২৪ ঘণ্টায় এলে → পুশ (আগে ৫০০ user-day না হলে crash সতর্কতা কখনো আসত না) | ভুল URL দিয়ে uptime চালানো হলো (লাইভ সাইট ছোঁয়া হয়নি): ১ম বার চুপ, ২য় বার সতর্কতা, ৩য় বার আর নয়। Crash চেক ২০ নভেম্বরের আসল crash-এ চালিয়ে দেখা হলো → সেদিন সতর্কতা দিত | প্রমাণিত; crash অংশ ১৬ Dec লাইভ |
| ৫ | রিবুটের পরে নিজে চালু | systemd: assisto, photo worker, tracker, postgres, redis, nginx, coturn, cron, certbot.timer — সব `enabled`; crontab ও `/etc/cron.d` রিবুটে থাকে | কোনো সার্ভিস বন্ধ → ops_watch পুশ (**নতুন:** আসল `postgresql@16-main` আর `redis-server`-ও দেখে) | photo worker জোর করে মেরে ফেলা হলো → ৫ সেকেন্ডে নিজে আবার চালু। `assisto` restart → ৪.৬ সেকেন্ডে health 200। সার্ভার রিবুট করা হয়নি | প্রমাণিত; ১৬ Dec nginx ও `postgresql@16-main`-এ `Restart=on-failure` যোগ হয়েছে (`/etc/systemd/system/<unit>.service.d/restart.conf`) |

**আপনার করণীয় (মালিক):**
1. **ইমেইল সতর্কতা এখন আপনার কাছে পৌঁছায় না।** Owner অ্যাকাউন্টের ইমেইল একটি নকল `@assisto.local` ঠিকানা, তাই প্রতিটি ইমেইল আটকে যায়; শুধু পুশ পৌঁছায়। আপনার আসল Gmail দিন → `backend/.env`-এ `OWNER_ALERT_EMAIL=<আপনার ইমেইল>` বসবে।
2. **সার্ভারের বাইরে থেকে পাহারা নেই।** পুরো সার্ভার বন্ধ হলে সার্ভার নিজে কিছু পাঠাতে পারে না। healthchecks.io-তে একটি ফ্রি অ্যাকাউন্ট খুলে (আপনার ইমেইলে) ৫ মিনিটের একটি চেক বানান, তার ping URL দিন → `backend/.env`-এ `OPS_DEADMAN_URL=...`। তখন ৫ মিনিট খবর না এলে healthchecks.io আপনাকে ইমেইল করবে। (GitHub `uptime.yml` চালু আছে ও সবুজ, কিন্তু GitHub আসলে দিনে প্রায় একবার চালায় — ৩০ মিনিটে নয় — তাই এর ওপর ভরসা করা যায় না।)
3. R2-তে পুরনো কপি নিজে মোছে না (৩৫ MB/দিন; ফ্রি ১০ GB-তে প্রায় ৯ মাস)। চাইলে Cloudflare R2 → bucket → Lifecycle rule: ৯০ দিনের পুরনো মুছুন।

**সব স্বয়ংক্রিয় কাজের তালিকা:**

**নিজে চলে (কেউ না থাকলেও):**
| কী | কখন | কোথায় |
|---|---|---|
| এনক্রিপ্টেড ব্যাকআপ + R2 কপি | রোজ 02:15 UTC | `/etc/cron.d/assisto-backup` → `migration/backup.sh` (লোকালে শেষ ৭টি; R2 না গেলে exit 3 → সতর্কতা) |
| Restore drill | মাসের ১ তারিখ 02:30 UTC | `/etc/cron.d/assisto-app` → `restore_test.sh` |
| offsite_check | প্রতি ঘণ্টা :50 | R2-এ নতুন ব্যাকআপ আছে কিনা (শুধু পড়ে) — `/etc/cron.d/assisto-app` |
| ops_watch | প্রতি ৫ মিনিট | সব job/সার্ভিস/crash হার দেখে; ব্যর্থ হলে মালিককে **পুশ + ইমেইল** (একবার, দিনে একবার মনে করানো, ঠিক হলে জানানো) |
| uptime_check | প্রতি ২ মিনিট | API, gunicorn, TLS মেয়াদ, ডিস্ক ≥ ৮০% → মালিককে সতর্কতা |
| GitHub `uptime.yml` | কাগজে প্রতি ৩০ মিনিট, আসলে GitHub দিনে ~১ বার চালায় | সার্ভারের বাইরে থেকে; ব্যর্থ হলে GitHub মেইল পাঠায় — দেরিতে। আসল বাইরের পাহারা = `OPS_DEADMAN_URL` (উপরে করণীয় ২) |
| watchdog | প্রতি ৫ মিনিট (root) | `assisto` বা `coturn` বন্ধ হলে restart (`/etc/cron.d/assisto-watchdog`) |
| disk guard | প্রতি ঘণ্টা :20 | `bin/disk_guard_daily.sh` (নিরাপদ পরিষ্কার) |
| সার্টিফিকেট নবায়ন | দিনে ২ বার | `certbot.timer` |
| রাতের CI | 20:30 UTC `reality`, 20:40 `perf2gb`, 21:00 `e2e`, 21:40 `website`; সাপ্তাহিক `ios`, `storage-cleanup`; মাসিক `nearby_data`, `map_tiles`, `transit_data` | GitHub Actions |
| অ্যাপের কাজ | reminder, কল sweep, billing, payments, ট্র্যাকার, CCTV, retention, HalalAdz bot poll ইত্যাদি | `/etc/cron.d/assisto-app`, `assisto-jobs2`, আর `crontab -l` |

**Claude ছাড়া যা চলে না (সৎভাবে):**
- `ci/*` লেন-শাখাগুলো জোড়া লাগানো (integration), `ci/b<সংখ্যা>` build বানানো আর `main`-এ তোলা — মানুষকে করতে হবে।
- নতুন build-এর upload স্ক্রিপ্ট (`auto_upload_<N>.sh`) বানিয়ে চালানো — রানবুক ৭ হাতে।
- কমিটের পর backend deploy — রানবুক ১ হাতে (স্বয়ংক্রিয় deploy নেই)।
- `QUALITY_BOARD_BN.md`, `STATUS_FOR_OWNER.md`, `REMAINING_WORK_BN.md` হালনাগাদ; রাত ৯টার বোর্ড-লাইন।
- রাতের AI পরীক্ষা: `ai_exam` / `ai_reply_exam` কোনো cron-এ নেই; `ai-eval.yml` শুধু push-এ চলে। হাতে: `cd ~/assisto/backend && ../.venv/bin/python manage.py ai_reply_exam`।
- Play declaration, production rollout, tester তালিকা — সবসময় মালিক।
- `~/nudge.sh` (crontab, প্রতি ৩০ মিনিট) শুধু Claude-এর tmux সেশনকে ঠেলে; Claude না থাকলে `crontab -e` দিয়ে লাইনটি মুছে দিতে পারেন।
- সার্ভার-শুধু স্ক্রিপ্ট `~/assisto/bin/` আর `~/release_ready/` **git-এ নেই**, তবে রাতের ব্যাকআপে আছে (`backup.sh` এগুলো প্রতিটি বান্ডেলে রাখে, R2-তেও যায়)।

---

## ৮. খোলা প্রশ্ন (মালিক উত্তর দিয়ে এখানে লিখুন)
1. AWS, Namecheap, Play, AdMob, Firebase, Cloudflare, GitHub — কোন ইমেইলে লগইন, 2FA কোন ফোনে? দ্বিতীয় কোনো বিশ্বস্ত মানুষের অ্যাক্সেস আছে কি?
2. সার্ভারের IP কি AWS **Elastic IP** (restart-এ বদলায় না)? SSH key-এর কপি কোথায়?
3. ব্যাকআপ পাসফ্রেজের (`~/.assisto_backup_pass`) কপি সার্ভারের বাইরে কোথাও আছে কি? না থাকলে সার্ভার হারালে R2-এর ব্যাকআপ খোলা যাবে না।
4. Keystore ব্যাকআপ: `KEY_BACKUP_PASSPHRASE` সেট করে `keystore-backup.yml` কবে চালাবেন?
5. `~/assisto/bin/` আর `~/release_ready/auto_upload_template.sh` repo-তে (যেমন `deploy/ops/bin/`) রাখা হবে কি? এগুলোতে গোপন মান নেই, কিন্তু এখন শুধু সার্ভারে।
6. ওয়েবসাইট APK সবসময় production-এর versionCode-এ থাকবে, নাকি closed testing-এর?
7. `OPS_DEADMAN_URL` (Healthchecks.io) বসানো আছে কি? না থাকলে ops_watch নিজে বন্ধ হলে কেউ জানবে না (GitHub uptime শুধু API দেখে)।
8. Claude ছাড়া integration/deploy কে করবেন — কোনো ডেভেলপার ঠিক করা আছে কি?
9. Assisto Share: নতুন PDF (admin_review ইভেন্ট ও সিদ্ধান্ত পাঠানোর ঠিকানা) কবে আসবে? অনুমোদিত দুটি মকআপ ছবি `docs/`-এ রাখবেন কি?
10. ব্র্যান্ডের রং: নীল→বেগুনি নাকি নতুন লোগোর নীল→সবুজ (কোডে এখন নীল→সবুজ)?
