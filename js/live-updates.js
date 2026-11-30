
async function loadLiveUpdates() {
  const sections = {
    "भर्ती नोटिफिकेशन": "recruitmentBox",
    "केंद्र सरकार योजनाएं": "schemeBox",
    "सरकारी परिणाम": "resultBox",
    "Admit Card": "admitCardBox",
    "Answer Key": "answerKeyBox"
  };

  try {
    const response = await fetch(
      "data/notices.json?t=" + Date.now()
    );

    if (!response.ok) {
      throw new Error("Update data not found");
    }

    const data = await response.json();

    Object.entries(sections).forEach(([category, id]) => {
      const box = document.getElementById(id);
      if (!box) return;

      const items = (data.notices || [])
        .filter(item => item.category === category);

      box.innerHTML = "";

      if (items.length === 0) {
        box.innerHTML = "<p>नया अपडेट जल्द उपलब्ध होगा।</p>";
        return;
      }

      items.forEach(item => {
        const article = document.createElement("div");
        article.className = "live-notice";

        const link = document.createElement("a");
        link.href = item.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = item.title;

        article.appendChild(link);
        box.appendChild(article);
      });
    });

    const updated = document.getElementById("lastUpdated");
    if (updated) {
      updated.textContent =
        "Last Updated: " + (data.last_updated || "Available");
    }

  } catch (error) {
    console.error("Live Update Error:", error);
  }
}

loadLiveUpdates();

setInterval(loadLiveUpdates, 5 * 60 * 1000);
