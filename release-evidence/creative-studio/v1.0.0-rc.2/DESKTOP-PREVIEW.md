# Test SWA Creative Studio RC.2 on desktop

This local marketplace contains the same validated RC.2 package and one local listing named SWA Creative Studio. It uses the existing plugin package name and version. The workspace plugin stays on v0.9.0. The marketplace archive has no publishing step.

1. Download and extract `swa-creative-studio-rc2-desktop-preview.zip` on your computer.
2. Open the new ChatGPT desktop app on macOS or Windows and sign in to the same account and workspace. In Codex, open the extracted `swa-creative-studio-rc2-desktop-preview` folder as a local project.
3. Restart the desktop app. Open the **Plugins Directory** in **Work** or **Codex**, select the **SWA Creative Studio RC.2 Preview** source, and install **SWA Creative Studio** from that source. If Codex CLI is installed and the source does not appear, open a terminal in the extracted folder and run `codex plugin marketplace add .`. Restart the app and check the directory again.
4. In a new chat using the local plugin, verify version `1.0.0-rc.2`. The workspace listing remains v0.9.0. Start with the print sizing prompt or a local protected-edit smoke test.
5. Extract the included host acceptance ZIP to a private evidence folder. Read its run instructions and keep the exact tool, desktop view and version in the evidence for each run. Desktop results verify the behavior seen in that desktop session. Keep the final workspace smoke check pending until the intended release can be tested there.

For the local production scripts, use Python 3.11 or newer and install the packaged dependencies with `python -m pip install -r plugins/swa-creative-studio/evaluation/requirements.txt`. The desktop app or workspace may still need to provide the native image generation and local execution capabilities required by individual cases.

To resume the development conversation, check **ChatGPT → Work → Recents** on the same account and workspace. Cloud Work chats sync to desktop. Codex chats have separate history. If this thread is absent, start a desktop Codex chat in the extracted folder and give it this instruction:

> Continue SWA Creative Studio RC.2 acceptance. Load this local preview and the host acceptance kit. Start from the three completed local print runs. Preserve all evidence and keep the workspace v0.9.0 release active until the release gate is met.

[OpenAI desktop app guide](https://help.openai.com/en/articles/20001276-moving-to-the-new-chatgpt-desktop-app)
[OpenAI local plugin testing guide](https://developers.openai.com/plugins/deploy/connect-chatgpt#test-the-complete-plugin)
