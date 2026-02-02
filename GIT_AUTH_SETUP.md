# GitHub Authentication Setup

## Option 1: Personal Access Token (Recommended)

### Step 1: Generate Token on GitHub
1. Go to: https://github.com/settings/tokens
2. Click **"Generate new token"** (classic)
3. Give it a name: `StructCrew LeadGen`
4. Select scopes:
   - ✅ `repo` (Full control of private repositories)
5. Click **"Generate token"**
6. **COPY THE TOKEN IMMEDIATELY** (you won't see it again!)

### Step 2: Configure Git

```bash
# Set your Git identity
git config --global user.name "Your Name"
git config --global user.email "your@email.com"

# Store credentials
git config --global credential.helper store

# Now push - it will ask for credentials
cd "C:\Users\Asus\Desktop\Hookkapaani New Projects\StructCrew_LeadGen"
git push origin main
```

When prompted:
- **Username:** Your GitHub username
- **Password:** Paste your Personal Access Token (not your GitHub password!)

---

## Option 2: SSH Key (More Secure)

### Step 1: Generate SSH Key
```bash
# Check if you already have one
ls ~/.ssh/id_rsa.pub

# If not, generate one
ssh-keygen -t rsa -b 4096 -C "your@email.com"

# Start SSH agent
ssh-agent -s
ssh-add ~/.ssh/id_rsa
```

### Step 2: Add to GitHub
1. Copy your public key:
   ```bash
   cat ~/.ssh/id_rsa.pub
   ```
2. Go to: https://github.com/settings/keys
3. Click **"New SSH key"**
4. Paste the key and save

### Step 3: Update Remote URL
```bash
# Change from HTTPS to SSH
git remote set-url origin git@github.com:yashrakhiani/sc-cloud.git

# Push
git push origin main
```

---

## Quick Commands Summary

```bash
# After getting your token, run these:
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
git config --global credential.helper store
cd "C:\Users\Asus\Desktop\Hookkapaani New Projects\StructCrew_LeadGen"
git push origin main

# Enter your GitHub username and token when prompted
```

---

## Verify It Worked

After pushing, check:
```bash
git log --oneline -3
git status
```

You should see:
- Your commit "✨ Major Release: StructCrew LeadGen Pro v2.0"
- "Your branch is up to date with 'origin/main'"

---

## Need Help?

GitHub Docs: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token

**Token Scopes Required:**
- ✅ repo (Full control of private repositories)
- ✅ read:org (if pushing to organization repos)
