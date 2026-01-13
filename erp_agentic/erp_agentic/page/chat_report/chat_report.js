frappe.pages['chat-report'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: '🧠 Agentic SQL Chat',
		single_column: true
	});

	page.body.html(`
		<style>
			:root {
				--bg-main: #0f172a;
				--bg-panel: #020617;
				--bg-user: #2563eb;
				--bg-bot: #1e293b;
				--border: #334155;
				--text-main: #e5e7eb;
				--text-muted: #94a3b8;
				--accent: #38bdf8;
			}

			.chat-wrapper {
				display: flex;
				flex-direction: column;
				height: 85vh;
				background: linear-gradient(160deg, #020617, #020617, #020617);
				border-radius: 14px;
				padding: 14px;
				border: 1px solid var(--border);
			}

			.chat-box {
				flex: 1;
				overflow-y: auto;
				padding: 12px;
				scroll-behavior: smooth;
			}

			.message-row {
				display: flex;
				align-items: flex-end;
				margin-bottom: 14px;
			}

			.message-row.user {
				justify-content: flex-end;
			}

			.message-row.bot {
				justify-content: flex-start;
			}

			.message {
				max-width: 75%;
				padding: 12px 14px;
				border-radius: 14px;
				font-size: 14px;
				line-height: 1.45;
				white-space: pre-wrap;
				box-shadow: 0 4px 10px rgba(0,0,0,0.35);
				color: var(--text-main);
			}

			.user .message {
				background: linear-gradient(135deg, #2563eb, #1d4ed8);
				border-bottom-right-radius: 4px;
			}

			.bot .message {
				background: var(--bg-bot);
				border: 1px solid var(--border);
				border-bottom-left-radius: 4px;
			}

			.avatar {
				width: 36px;
				height: 36px;
				border-radius: 50%;
				display: flex;
				align-items: center;
				justify-content: center;
				margin: 0 8px;
				font-size: 18px;
				background: #020617;
				border: 1px solid var(--border);
				color: var(--accent);
				flex-shrink: 0;
			}

			.input-bar {
				display: flex;
				gap: 10px;
				padding-top: 12px;
				border-top: 1px solid var(--border);
			}

			#user-input {
				flex: 1;
				background: #020617;
				color: var(--text-main);
				border: 1px solid var(--border);
				border-radius: 12px;
				padding: 12px;
				font-size: 14px;
				height: 60px;
				resize: none;
			}

			#user-input::placeholder {
				color: var(--text-muted);
			}

			#send-btn {
				border-radius: 12px;
				padding: 0 18px;
				font-weight: 600;
				background: linear-gradient(135deg, #38bdf8, #2563eb);
				border: none;
				color: #020617;
			}

			#send-btn:disabled {
				opacity: 0.6;
			}
		</style>

		<div class="chat-wrapper">
			<div id="chat-box" class="chat-box"></div>

			<div class="input-bar">
				<textarea id="user-input" placeholder="Ask your SQL question…"></textarea>
				<button id="send-btn" class="btn">
					➤
				</button>
			</div>
		</div>
	`);

	const chatBox = page.body.find('#chat-box');
	const input = page.body.find('#user-input');
	const sendBtn = page.body.find('#send-btn');

	function addMessage(text, sender = "bot") {
		const avatar = sender === "user" ? "👤" : "🤖";

		chatBox.append(`
			<div class="message-row ${sender}">
				${sender === "bot" ? `<div class="avatar">${avatar}</div>` : ``}
				<div class="message">
					${frappe.utils.escape_html(text)}
				</div>
				${sender === "user" ? `<div class="avatar">${avatar}</div>` : ``}
			</div>
		`);

		chatBox.scrollTop(chatBox[0].scrollHeight);
	}

	sendBtn.on('click', sendMessage);

	input.on('keydown', function (e) {
		if (e.key === 'Enter' && !e.shiftKey) {
			e.preventDefault();
			sendMessage();
		}
	});

	function sendMessage() {
		const query = input.val().trim();
		if (!query) return;

		addMessage(query, "user");
		input.val("");
		sendBtn.prop("disabled", true);

		addMessage("Thinking…", "bot");

		frappe.call({
			method: "erp_agentic.apis.agent.text_sql_query",
			type: "POST",
			args: { user_query: query },
			callback: function (r) {
				chatBox.children().last().remove();
				const result = r.message?.result;

				if (result) {
					addMessage(result, "bot");
				} else {
					addMessage("⚠️ Response received but result missing", "bot");
				}
			},
			error: function () {
				chatBox.children().last().remove();
				addMessage("❌ Something went wrong", "bot");
			},
			always: function () {
				sendBtn.prop("disabled", false);
			}
		});
	}
};
