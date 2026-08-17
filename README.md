# Management Bot — VIP Channel Subscription Bot

A Telegram bot that sells subscriptions to a private (VIP) channel and moderates a group.
Built with Python 3.13, aiogram 3, SQLAlchemy 2 (async), PostgreSQL 16 and runs in Docker.

## Features

- Paid access to a private VIP channel (invite links with expiry).
- **Manual payments**: you define the account details (USDT wallet, Skrill email, card) in `.env`. The buyer sends the money, uploads a **screenshot of the transfer**, and an **admin approves or rejects it** with one tap.
- Expiring subscriptions with automatic reminders.
- Countdown worker that revokes expired invites and frees stale payments.
- Group moderation commands: `/ban`, `/unban` (syncs the ban to the database).

---

## 1. What you need

| Thing | What for |
|---|---|
| A VPS (virtual server) | To run the bot 24/7 |
| A domain name | Nice to have for HTTPS — **not required** for manual payments |
| A Telegram bot token | From @BotFather |
| Payment accounts | Whatever you accept money on (USDT wallet, bank card, Skrill, ...) |
| Docker on the server | The easiest path (recommended). Running without Docker is possible but not covered here |

---

## 2. Getting a VPS

Any VPS with at least **2 GB RAM**, 1–2 vCPU and ~20 GB SSD is enough. Ubuntu 22.04/24.04 is recommended.

Good, cheap options (prices are approximate, 2026):

| Provider | Price | Notes |
|---|---|---|
| **Hetzner** (`hetzner.com`) — *recommended* | ~€4–5/month (~$5) for CX22 | Best value, reliable, easy to scale. |
| DigitalOcean | $6/month (2 GB plan) | Simple UI, huge docs. |
| Vultr | $5–6/month | Similar to DO. |
| Contabo | ~€5–7/month | More RAM for the money, support can be slower. |
| OVHcloud | ~$4–6/month | Good US/EU presence. |

> Pick a region **close to your users** (usually EU or North America).

---

## 3. Getting a domain (optional)

For manual payments you **don't need a domain at all** — the bot only talks to Telegram via polling (outgoing HTTPS). A domain is only useful later if you ever add automatic payment webhooks.

If you still want one:
- **Namecheap** (`namecheap.com`) — cheap `.com` (~$10/year), beginner friendly.
- **Cloudflare** (`cloudflare.com`) — domains at cost price, also gives you free DNS **and free HTTPS proxy**.
- **GoDaddy** — more expensive, avoid if possible.

Cheap quick option (`~$1–3/year`): `.xyz`, `.top`, `.de`, etc.

---

## 4. Approximate total cost

| Item | One-time | Per year |
|---|---|---|
| Domain `.com` | ~$10 | $10/year |
| VPS (Hetzner CX22) | — | ~ €54 ($60) |
| Let's Encrypt certificate | free | free |
| SSL via Cloudflare (free plan) | free | free |

Total: roughly **$5–6/month** if you use a domain, or **$5/month** if you use the `sslip.io` trick without a domain.

---

## 5. Deployment (Docker, on the server)

### 5.1 Prepare the server

```bash
ssh root@YOUR_SERVER_IP

# update packages
apt update && apt upgrade -y

# install curl, git, docker + compose plugin
apt install -y curl git ca-certificates
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
```

Check Docker works:

```bash
docker --version && docker compose version
```

### 5.2 Get the code

```bash
git clone <your-repo-url> bot
cd bot
cp .env.example .env
nano .env        # fill in all your real credentials
```

### 5.3 Run the bot

```bash
docker compose up -d --build
docker compose logs -f bot     # watch the startup logs
```

The bot connects to Telegram via **polling** (outgoing HTTPS), so **no public port, nginx or SSL is required**. Nothing else to configure.

---

## 6. Configure the payments

In `.env`, `PAYMENT_DETAILS` is a JSON map: **payment method → account details** shown to the buyer. Only methods listed there appear in the bot.

Example:
```bash
PAYMENT_DETAILS={"usdt": "USDT TRC20: TPASTE_YOUR_REAL_ADDRESS", "skrill": "Skrill: payments@example.com"}
```

Supported method keys: `usdt`, `skrill`, `card`.

Payment flow:
1. Buyer picks a plan and a method → the bot shows the wallet/account details and the amount.
2. Buyer sends the money and uploads a **screenshot of the transfer**.
3. The screenshot is forwarded to every admin (from `ADMIN_IDS`) with **✅ Approve / ❌ Reject** buttons.
4. On **Approve** → the bot activates the subscription and sends the invite link to the buyer automatically.
   On **Reject** → the buyer gets a rejection notice.

---

## 7. Local development (without a server)

Copy env, run with Docker Compose; you'll get Postgres + migrations + bot:

```bash
cp .env.example .env   # on your machine, set DB_URL host to "localhost" instead of "db"
docker compose up -d --build
```

No webhooks are involved, so local testing works exactly like production — just use the real bot token.

---

## 8. Commands

```
/start                      Start, see menu
/plans                      Choose a plan and a payment method
/subscription               See your active subscription
/admin                      Admin panel (only for ADMIN_IDS)
/ban <reply/@username> [+ days]   Group admins: ban a member
/unban <reply/@username>          Group admins: unban a member
```