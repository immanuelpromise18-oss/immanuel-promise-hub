async function loadHub() {
  document.getElementById("year").textContent = new Date().getFullYear();

  try {
    const [cfgRes, vidRes] = await Promise.all([
      fetch("data/config.json", { cache: "no-store" }),
      fetch("data/videos.json", { cache: "no-store" }),
    ]);
    const cfg = await cfgRes.json();
    const vidData = await vidRes.json();

    renderConfig(cfg);
    renderVideos(vidData);
    wireSignup(cfg);
  } catch (err) {
    console.error("Failed to load hub data:", err);
  }
}

function renderConfig(cfg) {
  if (cfg.creatorName) document.getElementById("creator-name").textContent = cfg.creatorName;
  if (cfg.tagline) document.getElementById("creator-tagline").textContent = cfg.tagline;

  const links = cfg.links || {};
  if (links.youtubeSubscribe) document.getElementById("btn-youtube").href = links.youtubeSubscribe;
  if (links.tiktokProfile) document.getElementById("btn-tiktok").href = links.tiktokProfile;

  const waBtn = document.getElementById("btn-whatsapp");
  if (links.whatsappChannel) {
    waBtn.href = links.whatsappChannel;
    waBtn.target = "_blank";
    waBtn.rel = "noopener";
  } else {
    document.getElementById("label-whatsapp").textContent = "Join VIP WhatsApp & Alert List";
  }

  const tgBtn = document.getElementById("btn-telegram");
  if (links.telegramChannel) {
    tgBtn.href = links.telegramChannel;
    tgBtn.target = "_blank";
    tgBtn.rel = "noopener";
  } else {
    document.getElementById("label-telegram").textContent = "Get Instant Release Alerts";
  }

  const fbBtn = document.getElementById("btn-facebook");
  if (links.facebookPage) {
    fbBtn.href = links.facebookPage;
    fbBtn.target = "_blank";
    fbBtn.rel = "noopener";
    fbBtn.classList.remove("hidden");
  }

  if (cfg.featuredSingle) {
    const s = cfg.featuredSingle;
    if (s.title) document.getElementById("single-title").textContent = s.title;
    if (s.subtitle) document.getElementById("single-subtitle").textContent = s.subtitle;
    if (s.cover) document.getElementById("single-cover").src = s.cover;
    if (s.tiktokUrl) document.getElementById("single-tiktok").href = s.tiktokUrl;
  }
}

function renderVideos(vidData) {
  const videos = vidData.videos || [];
  const spotlight = document.getElementById("latest-video-spotlight");
  const grid = document.getElementById("video-grid");
  const syncEl = document.getElementById("sync-timestamp");

  if (vidData.lastSyncedAt) {
    const d = new Date(vidData.lastSyncedAt);
    syncEl.textContent = `Auto-synced ${d.toLocaleDateString()}`;
  }

  if (!videos.length) {
    spotlight.innerHTML = `<p class="muted">New videos syncing soon.</p>`;
    return;
  }

  const newest = videos[0];
  spotlight.innerHTML = `
    <iframe
      src="https://www.youtube.com/embed/${encodeURIComponent(newest.id)}"
      title="${escapeHtml(newest.title)}"
      referrerpolicy="strict-origin-when-cross-origin"
      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
      allowfullscreen
      loading="lazy"
    ></iframe>
    <div class="spotlight-meta">
      <h3>${escapeHtml(newest.title)}</h3>
      <p class="muted small">${escapeHtml(newest.summary || "")}</p>
    </div>
  `;

  const rest = videos.slice(1);
  grid.innerHTML = rest
    .map(
      (v) => `
      <a class="video-tile" href="${escapeAttr(v.url)}" target="_blank" rel="noopener">
        <img src="${escapeAttr(v.thumbnail)}" alt="${escapeAttr(v.title)}" loading="lazy" />
        <div class="video-tile-body">
          <div class="video-tile-title">${escapeHtml(v.title)}</div>
        </div>
      </a>
    `
    )
    .join("");

  const hubUrl = `${window.location.origin}${window.location.pathname}`;
  const broadcastMsg = [
    `🔥 NEW VIDEO OUT NOW — ${newest.title}`,
    ``,
    newest.summary || `Watch the brand-new release on IMMANUEL Promise!`,
    ``,
    `▶️ Watch on YouTube: ${newest.url}`,
    `🌐 All Music & Alerts: ${hubUrl}`,
    `#ImmanuelPromise #BibleMysteries #GhanaGospel`,
  ].join("\n");

  const previewBox = document.getElementById("broadcast-preview");
  previewBox.textContent = broadcastMsg;

  const shareBtn = document.getElementById("share-broadcast-btn");
  if (shareBtn) {
    shareBtn.addEventListener("click", async () => {
      const originalText = shareBtn.textContent;
      try {
        const res = await fetch("assets/og-preview.jpg");
        const blob = await res.blob();
        const file = new File([blob], "immanuel-promise-hub.jpg", { type: "image/jpeg" });

        if (navigator.canShare && navigator.canShare({ files: [file] })) {
          await navigator.share({
            title: newest.title,
            text: broadcastMsg,
            files: [file],
          });
          return;
        }
        if (navigator.share) {
          await navigator.share({
            title: newest.title,
            text: broadcastMsg,
            url: hubUrl,
          });
          return;
        }
        // Desktop fallback: download image + copy caption
        document.getElementById("download-broadcast-img").click();
        await navigator.clipboard.writeText(broadcastMsg);
        shareBtn.textContent = "Image Downloaded & Caption Copied!";
        setTimeout(() => {
          shareBtn.textContent = originalText;
        }, 3000);
      } catch (err) {
        if (err && err.name === "AbortError") return;
        shareBtn.textContent = "Use Download Image + Copy Caption";
        setTimeout(() => {
          shareBtn.textContent = originalText;
        }, 2500);
      }
    });
  }

  document.getElementById("copy-broadcast-btn").addEventListener("click", async () => {
    const btn = document.getElementById("copy-broadcast-btn");
    try {
      await navigator.clipboard.writeText(broadcastMsg);
      btn.textContent = "Copied! Paste into WhatsApp / Facebook";
    } catch {
      const ta = document.createElement("textarea");
      ta.value = broadcastMsg;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      btn.textContent = "Copied! Paste into WhatsApp / Facebook";
    }
    setTimeout(() => {
      btn.textContent = "Copy Caption";
    }, 2500);
  });
}

function wireSignup(cfg) {
  const form = document.getElementById("vip-signup-form");
  const feedback = document.getElementById("signup-feedback");
  const actionUrl = (cfg.links && cfg.links.emailSignupAction) || "";

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const formData = new FormData(form);
    if (actionUrl) {
      try {
        await fetch(actionUrl, {
          method: "POST",
          body: formData,
          headers: { Accept: "application/json" },
        });
        feedback.textContent = "You're on the VIP list! Watch your inbox for our next release.";
      } catch {
        feedback.textContent = "Saved! Also tap WhatsApp or Telegram above for instant alerts.";
      }
    } else {
      feedback.textContent =
        "Welcome! Tap YouTube Subscribe or Telegram/WhatsApp above so you get instant push alerts too!";
    }
    feedback.classList.remove("hidden");
    form.reset();
  });
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(str) {
  return escapeHtml(str);
}

loadHub();
