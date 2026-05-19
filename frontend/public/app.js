let token = localStorage.getItem("brand_forge_token") || "";
let campaigns = [];
let topics = [];
let lastScheduledPostId = "";

const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const headers = { "content-type": "application/json", ...(options.headers || {}) };
  if (token) headers.authorization = `Bearer ${token}`;
  const response = await fetch(path, { ...options, headers });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function setStatus(message) {
  $("status").textContent = message;
}

function renderDraft(draft) {
  return `
    <article class="draft">
      <h3>${draft.platform} · ${draft.status}</h3>
      <pre>${draft.body_copy}</pre>
      <p><strong>Visual:</strong> ${draft.visual_brief.subject}</p>
      <p>${(draft.hashtags || []).join(" ")}</p>
      <button onclick="approveDraft('${draft.id}')">Approve</button>
    </article>
  `;
}

function renderCalendarPost(post) {
  return `
    <article class="draft">
      <h3>${post.platform} · ${post.status}</h3>
      <p><strong>Scheduled:</strong> ${post.scheduled_at}</p>
      <pre>${post.copy}</pre>
      <p>${(post.hashtags || []).join(" ")}</p>
    </article>
  `;
}

function populateTopicSelect() {
  $("topicSelect").innerHTML =
    topics.map((topic) => `<option value="${topic.topic}">${topic.topic} (score ${topic.trend_score})</option>`).join("") ||
    '<option value="">No topics yet</option>';
}

async function refreshTopics() {
  if (!token) return;
  const result = await api("/api/topics/trending?min_score=0");
  topics = result.topics || [];
  populateTopicSelect();
}

async function refreshCalendar() {
  if (!token) return;
  const result = await api("/api/calendar");
  const posts = result.posts || [];
  $("calendar").innerHTML = posts.map(renderCalendarPost).join("") || "<p>No scheduled or published posts.</p>";
}

async function refresh() {
  if (!token) return;
  const me = await api("/api/me");
  $("credits").textContent = me.credits;
  campaigns = await api("/api/campaigns");
  $("campaignSelect").innerHTML = campaigns.map((c) => `<option value="${c.id}">${c.name}</option>`).join("");

  const drafts = await api("/api/drafts");
  $("drafts").innerHTML = drafts.map(renderDraft).join("") || "<p>No drafts yet.</p>";
  await refreshTopics();
  await refreshCalendar();
  setStatus(`Logged in as ${me.auth.email} for ${me.tenant.name}.`);
}

async function approveDraft(id) {
  await api(`/api/drafts/${id}/approve`, { method: "POST", body: "{}" });
  await refresh();
}

window.approveDraft = approveDraft;

$("signup").onclick = async () => {
  try {
    const data = await api("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ tenant_slug: "nestafar", email: $("email").value, password: $("password").value }),
    });
    token = data.token;
    localStorage.setItem("brand_forge_token", token);
    await refresh();
  } catch (error) {
    setStatus(error.message);
  }
};

$("login").onclick = async () => {
  try {
    const data = await api("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: $("email").value, password: $("password").value }),
    });
    token = data.token;
    localStorage.setItem("brand_forge_token", token);
    await refresh();
  } catch (error) {
    setStatus(error.message);
  }
};

$("createCampaign").onclick = async () => {
  try {
    const now = new Date();
    const end = new Date(Date.now() + 1000 * 60 * 60 * 24 * 90);
    await api("/api/campaigns", {
      method: "POST",
      body: JSON.stringify({
        name: $("campaignName").value,
        objective: $("objective").value,
        platforms: ["linkedin", "instagram"],
        start_at: now.toISOString(),
        end_at: end.toISOString(),
      }),
    });
    await refresh();
  } catch (error) {
    setStatus(error.message);
  }
};

$("generateDraft").onclick = async () => {
  try {
    const campaignId = $("campaignSelect").value;
    if (!campaignId) {
      setStatus("Create a campaign first.");
      return;
    }
    await api("/api/drafts/generate", {
      method: "POST",
      body: JSON.stringify({
        campaign_id: campaignId,
        platform: $("platform").value,
        persona: "solo_traveller",
        topic: $("topic").value,
        cta_url: "https://nestafar.com",
        provider_cost_usd: 0.03,
      }),
    });
    await refresh();
  } catch (error) {
    setStatus(error.message);
  }
};

$("ingestSignal").onclick = async () => {
  try {
    const result = await api("/api/signals/ingest", {
      method: "POST",
      body: JSON.stringify({
        source: $("signalSource").value,
        content_text: $("signalText").value,
        author: "campaign-studio",
        url: `https://signal.local/${Date.now()}`,
        raw_engagement_counts: { likes: 24, shares: 8, comments: 6, views: 290 },
        media_urls: [],
      }),
    });
    $("signalResult").textContent = JSON.stringify(result, null, 2);
    await refreshTopics();
  } catch (error) {
    setStatus(error.message);
  }
};

$("refreshTopics").onclick = async () => {
  try {
    await refreshTopics();
  } catch (error) {
    setStatus(error.message);
  }
};

$("generateIdeas").onclick = async () => {
  try {
    const selectedTopic = $("topicSelect").value;
    if (!selectedTopic) {
      setStatus("No topic selected.");
      return;
    }
    const ideas = await api("/api/ideas/generate", {
      method: "POST",
      body: JSON.stringify({
        topic: selectedTopic,
        persona: $("ideaPersona").value,
        platform: $("platform").value,
        count: 3,
      }),
    });
    $("ideasResult").textContent = JSON.stringify(ideas, null, 2);
  } catch (error) {
    setStatus(error.message);
  }
};

$("schedulePost").onclick = async () => {
  try {
    const campaignId = $("campaignSelect").value;
    if (!campaignId) {
      setStatus("Create a campaign first.");
      return;
    }
    const scheduledAt = new Date(Date.now() + 1000 * 60 * 15).toISOString();
    const result = await api("/api/calendar/schedule", {
      method: "POST",
      body: JSON.stringify({
        campaign_id: campaignId,
        platform: $("platform").value,
        copy: $("scheduleText").value,
        hashtags: ["#Nestafar", "#TravelAI"],
        datetime: scheduledAt,
        media_asset_ids: [],
      }),
    });
    lastScheduledPostId = result.post_id;
    $("publishResult").textContent = JSON.stringify(result, null, 2);
    await refreshCalendar();
  } catch (error) {
    setStatus(error.message);
  }
};

$("publishPost").onclick = async () => {
  try {
    if (!lastScheduledPostId) {
      setStatus("Schedule a post first.");
      return;
    }
    const result = await api("/api/calendar/publish", {
      method: "POST",
      body: JSON.stringify({ post_id: lastScheduledPostId }),
    });
    $("publishResult").textContent = JSON.stringify(result, null, 2);
    await refreshCalendar();
  } catch (error) {
    setStatus(error.message);
  }
};

$("stripeTopup").onclick = async () => {
  try {
    const result = await api("/api/payments/stripe/topups", {
      method: "POST",
      body: JSON.stringify({ amount_minor: 2500, currency: "usd" }),
    });
    $("paymentResult").textContent = JSON.stringify(result, null, 2);
  } catch (error) {
    setStatus(error.message);
  }
};

$("razorpayTopup").onclick = async () => {
  try {
    const result = await api("/api/payments/razorpay/topups", {
      method: "POST",
      body: JSON.stringify({ amount_minor: 250000, currency: "inr" }),
    });
    $("paymentResult").textContent = JSON.stringify(result, null, 2);
  } catch (error) {
    setStatus(error.message);
  }
};

refresh().catch(() => {});

