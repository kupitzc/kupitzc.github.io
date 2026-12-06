# Free Hosting & Optional Custom Domain Guide (`colinkupitz-site`)

This site is 100% static HTML/CSS (zero backend, zero monthly hosting fees, automatic free HTTPS) and is pre-wired for **`https://kupitzc.github.io/`** and **`https://github.com/kupitzc/midas-eval`**.

---

## Option A — `$0 / month` Forever on GitHub Pages (Start Here)

1. **Create a public repository on GitHub named exactly `kupitzc.github.io`** (empty—do not add README/license).
2. **Push this folder:**
   ```powershell
   Set-Location "C:\mira\projects\web\colinkupitz-site"
   git remote add origin https://github.com/kupitzc/kupitzc.github.io.git
   git push -u origin main
   ```
3. **Verify live (~1–2 minutes):**
   - Go to GitHub repo **Settings → Pages** and confirm Source is `Deploy from a branch` (`main` / `/ (root)`).
   - Your live HTTPS site is automatically up at **`https://kupitzc.github.io/`** for **`$0` forever**.

---

## Option B — Add `colinkupitz.com` Later (~`$10–$12 / year`, Optional)

Whenever you want a custom domain:
1. Buy `colinkupitz.com` at **Cloudflare Registrar** (at-cost wholesale, ~`$10.44/yr` + free WHOIS privacy) or **Porkbun** (~`$11/yr` + free privacy).
2. In your DNS panel, add these 4 `A` records for `@` (root) pointing to GitHub Pages:
   - `185.199.108.153`
   - `185.199.109.153`
   - `185.199.110.153`
   - `185.199.111.153`
   Plus 1 `CNAME` record for `www` pointing to `kupitzc.github.io`.
3. In GitHub repo **Settings → Pages → Custom domain**, enter `colinkupitz.com`, save, and check **Enforce HTTPS** (GitHub provisions the SSL certificate free automatically).

---

## Preview Locally Before Pushing

Double-click `index.html` in File Explorer, or run:
```powershell
python -m http.server 8000 -d "C:\mira\projects\web\colinkupitz-site"
```
and open `http://localhost:8000/` in your browser.
