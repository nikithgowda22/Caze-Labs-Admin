(() => {
  document.addEventListener("DOMContentLoaded", () => {
    const BASE_URL = window.location.origin;

    const css = `
      #chat-widget-container{position:fixed;bottom:20px;right:20px;z-index:1000;display:flex;flex-direction:column;align-items:flex-end;}
      #chat-window{width:370px;height:500px;background:#fff;border-radius:12px;
        box-shadow:0 10px 25px rgba(0,0,0,.2);display:flex;flex-direction:column;
        opacity:0;transform:scale(.95) translateY(10px);transition:.2s;visibility:hidden;
        min-width:300px;min-height:400px;overflow:hidden;position:absolute;bottom:70px;right:0;}
      #chat-header{background:#007bff;padding:12px 15px;display:flex;
        justify-content:space-between;align-items:center;color:#fff;cursor:grab;}
      #chat-header h3{margin:0;font-size:1.1em;font-weight:600;}
      #close-btn{background:none;border:0;font-size:28px;cursor:pointer;color:#f0f0f0;}
      #chat-iframe{flex:1;border:none;width:100%;height:100%;background:#fff;}
      .chat-launcher{display:flex;align-items:center;gap:12px;cursor:grab;}
      .chat-label{background:#007bff;color:#fff;padding:8px 16px;border-radius:20px;
        font-size:14px;font-weight:bold;box-shadow:0 2px 6px rgba(0,0,0,.2);}
      #chat-icon{background:#007bff;color:#fff;width:60px;height:60px;border-radius:50%;
        display:flex;align-items:center;justify-content:center;font-size:26px;
        box-shadow:0 4px 8px rgba(0,0,0,.2);transition:.2s;}
      .chat-launcher:hover #chat-icon{transform:scale(1.1);}
      #chat-widget-container.chat-open #chat-window{opacity:1;transform:scale(1) translateY(0);visibility:visible;}
    `;
    document.head.appendChild(Object.assign(document.createElement("style"), { innerHTML: css }));

    document.body.insertAdjacentHTML("beforeend", `
      <div id="chat-widget-container">
        <div id="chat-window">
          <div id="chat-header"><h3>Sam Here!</h3><button id="close-btn">&times;</button></div>
          <iframe id="chat-iframe" src="${BASE_URL}/chat.html"></iframe>
        </div>
        <div class="chat-launcher">
          <span class="chat-label">Ask SAM</span>
          <div id="chat-icon">💬</div>
        </div>
      </div>
    `);

    const container = document.getElementById("chat-widget-container"),
          chatWindow = document.getElementById("chat-window"),
          launcher = document.querySelector(".chat-launcher"),
          closeBtn = document.getElementById("close-btn");

    launcher.onclick = () => container.classList.add("chat-open");
    closeBtn.onclick = () => container.classList.remove("chat-open");
  });
})();
