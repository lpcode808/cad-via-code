# Run this with an AI agent

How to get another AI agent to do code-CAD work: write a script, export a mesh, check it, and hand a file to a person who prints it. There are two places an agent can run:

- **Cloud (web):** the agent runs on the vendor's servers. You open a web page or app, upload files and download results. Nothing is installed on your computer.
- **Local:** the agent runs on your own computer, with your installed tools and files. The model still runs in the vendor's cloud, but the commands it runs, and the files it writes, are yours.

> **As of Nov 2026.** Vendor products change every few months. Every claim on this page carries a source number such as [4], listed under Sources. A claim tagged `tentative` could not be confirmed on a current vendor page. Test it with a one-line command before you rely on it. This is the only page that names AI vendors. Elsewhere the notes say "an AI assistant".

## The short version

1. The code-CAD stack is Python (CadQuery or build123d), OpenSCAD, headless Blender and trimesh. A cloud sandbox is a Linux machine you do not control, so first find out which of those it has.
2. Cloud is the quickest start. Local is the one that can render, keep a stable setup and handle large files.
3. In either place, do not accept "done". Open the exported file yourself and run the checks in [Verify before printing](#verify-before-printing).

## Cloud or local? (as of Nov 2026)

![Decision flow. Files on your computer lead to a local agent. Otherwise a chat that can run code and return files is enough. A chat that cannot run code gives you a script to run yourself. Every route ends by re-opening the exported file and checking it.](../assets/diagrams/decision.svg "Pick a place, then check the file the same way in every case.")

| You want | Cloud (vendor's servers) | Local (your computer) |
|---|---|---|
| Start in minutes, nothing to install | Yes: a web page and an account | No: install Python, a CAD library and an agent first |
| A CAD library such as CadQuery | Maybe. Depends on whether the sandbox can reach a package index (see each vendor below) | Yes: `pip install cadquery` on Linux, macOS or Windows [24] |
| Blender renders | `tentative`: no vendor page lists Blender as installed. Expect to install the `bpy` wheel or find it missing (L54) | Yes, if Blender is installed. The GPU is yours |
| A setup that is the same every time | No: sandboxes reset and packages vanish | Yes: a virtual environment and a script you keep |
| Large or many files | Limited by each vendor's upload caps (below) | Limited by your disk |
| Long unattended runs | Some vendors keep a session going after you close the tab [12]. Chat sandboxes expire when idle [3] | Runs while your computer is awake. You approve commands |
| Keeping files on your computer | No: uploads go to the vendor | Files stay local. Only the conversation goes to the model |
| Seeing the code the agent ran | Hidden behind the chat on some pages. Ask for the full script | The script is a file on your disk |

If you are not sure, start in the cloud with a small part. Move to local when you need renders, repeatability or big files.

## Cloud options

### ChatGPT (chat sandbox, Projects, Codex cloud)

*As of Nov 2026.*

- **What it runs.** ChatGPT writes and runs Python in a container, and a Jan 2026 report found it can also run Bash and Node.js [4]. Download your results from the chat.
- **Packages.** One report says `pip install` works through a vendor proxy while the container has no other outbound network [4]. A later third-party page says the opposite: no outbound access, so no `pip` [5]. `tentative`. Ask the agent to try `pip install cadquery trimesh` and quote the output.
- **Blender, OpenSCAD, CadQuery preinstalled?** `tentative`: no vendor page lists them. If the agent says a tool is missing, see L210 (name the substitute, do not fake the result).
- **Upload.** Documents up to 512 MB each, text capped at 2 million tokens, images 20 MB, spreadsheets about 50 MB, 80 files per 3 hours [1]. STL is not named on that page: `tentative`. If an STL is refused, send it zipped or send the source script instead.
- **Projects.** A project holds 5 files (Free), 25 (Go, Plus) or 40 (Edu, Pro, Business, Enterprise), and 10 files can be added at once [2]. Put the prompt card in the project instructions and the script in the project files. Whether a project chat can run code is not stated on that page: `tentative`.
- **Session limits.** The API version of the sandbox expires after 20 minutes idle and the files are then gone [3]. A third-party page says the chat version also recycles after about an hour [5]: `tentative`. Download every file as soon as it exists.
- **No GPU.** A third-party page says the container has no GPU [5]: `tentative`. Plan on small, quick renders or render locally.
- **Codex cloud (agent tasks).** Runs a task in its own cloud workspace and can work while your computer is asleep [7]. A setup script installs tools and runs with internet access. The agent itself has internet off unless you turn it on for that environment [7, 29]. The internet page describes the legacy cloud experience: `tentative` for the current one. Put `pip install cadquery trimesh` in the setup script.
- **Gotchas.** Code and results may be folded away in the web page: ask "show the full script in one code block". The chat can say it ran something it did not (L124).

### Claude (chat with code execution, Projects, Claude Code on the web)

*As of Nov 2026.*

- **Chat code execution and file creation.** On every plan the chat can run code and make downloadable files. On Free, Pro, Max and Ultra, network access is on by default so it can install packages from approved sources. Team and Enterprise owners control network access, and the help page describes the Team default two different ways, so check Settings > Capabilities [9].
- **Upload.** Chats take 500 MB per file and 20 files. Project files take 30 MB per file, with text extracted from them [10]. STL is not on the supported-type list: `tentative`. If it is refused, upload the generating script instead.
- **Projects.** Project files persist across conversations and fit inside the model's context window [10]. Use them for the prompt card and the script.
- **Packages and tools.** Package installs from approved sources are allowed on individual plans [9]. Blender is not mentioned: `tentative` (L54).
- **The API code-execution tool is different.** It has no internet and only preinstalled libraries, and its container expires after 30 days [11]. A CAD library that is not preinstalled cannot be added there.
- **Claude Code on the web.** Available on Pro, Max, Ultra and Team plans. Each session is a fresh Ubuntu 24.04 virtual machine with Python, pip and uv, C and C++ compilers, cmake, Node.js and a Chrome install [12, 13]. The machine can reach package registries (PyPI is on the list) and Ubuntu package mirrors. A setup script runs as root, so `apt install` works [13]. No CAD tools are in the preinstalled table: add them in the setup script. It works on a GitHub repository (or a local bundle upload), and you collect results from the branch it pushes [12].
- **Session limits.** A command times out after 2 minutes by default (up to 10 if asked) and then moves to the background. An idle session pauses after a few minutes and the machine can later be reclaimed [13]. Commit often.
- **Gotchas.** Setup-script installs persist across sessions. Installs made mid-session do not [13]. Put the install commands in the setup script.

### Gemini (app, API code execution, managed agent)

*As of Nov 2026.*

- **Gemini app, files.** Up to 10 files per prompt, 100 MB each (video 2 GB). A zip can hold up to 10 files and 100 MB [15]. STL support is not stated: `tentative`.
- **Gemini app, agent mode.** Announced in May 2025 as a way to complete multi-step tasks such as web research [27]. No current page says it runs a CAD script: `tentative`. Do not rely on it for CAD.
- **Gemini API code execution.** Python only. The library list is fixed (NumPy, SciPy, Matplotlib, OpenCV, Pillow and others, with no CAD or mesh library). There are no installs, the runtime limit is 30 seconds, and graphs come back as images. It cannot return an STL [16]. Use it for quick arithmetic, not for building parts.
- **Managed agent on the Gemini API (the "Antigravity agent").** In preview. Runs Bash, Python and Node.js in a Linux sandbox hosted by Google. Can install packages. Files persist across turns if you reuse the same environment. Outbound network is open by default [17, 18]. You upload files and download them through the API (a tar archive for whole folders) [18]. It needs a short Python or JavaScript program to drive it, so it suits someone comfortable with code.
- **Gotchas.** Reuse the environment id or your files are gone. Check the "fair usage" storage limit [18].

### Google Antigravity (an agentic IDE: local, with cloud models)

*As of Nov 2026.*

- **Where it runs.** Antigravity is installed on your computer (macOS, Windows, Linux) as an IDE, a command-line tool and an SDK [19]. Commands the agent runs, and the files it edits, are on your machine. So it is a **local** option, not a cloud sandbox.
- **Which models.** The IDE uses Google-hosted models (Gemini, and some Claude models depending on plan) from a built-in picker [20]. A third-party write-up says it does not accept your own API key or a local model in the IDE: `tentative`. The SDK can run local models [21].
- **What to paste.** The same prompt card as anywhere else. Open a folder that holds the script and a `README` with the checks.
- **Gotchas.** Model names and plan limits change every few months, and some models are scheduled for removal [20]. Read the model page when you set up.

## Local options

*As of Nov 2026.* Local means: you install the tools, the agent runs commands in a terminal on your computer, and you approve what it does.

### Set up the tools once

Do the one-time setup on the [home page](../README.md#for-humans) in your project folder. Then record what you installed:

```bash
python -m pip freeze > requirements.txt
```

If you use OpenSCAD and have a `part.scad`, this exports it:

```bash
openscad -o part.stl part.scad
```

If you have Blender and a render script, this runs it without a window:

```bash
blender -b --factory-startup --python-exit-code 1 -P script.py -- part.stl out.png
```

Notes on each tool:

- Python and a virtual environment. CadQuery installs with `pip install cadquery` on Linux, macOS and Windows, and the vendor says the conda route is better tested [24]. build123d is a Python package from the same family [28].
- OpenSCAD from its command line: `openscad -o part.stl part.scad` [26].
- Blender, headless: `blender -b --factory-startup --python-exit-code 1 -P script.py -- args` [25]. Without `--python-exit-code 1` a Python error can still exit 0 (L50).
- trimesh and a mesh-boolean package for the checks (stage 4).
- Pin the versions in a `requirements.txt` so a rerun gives the same result (for OpenSCAD, see L17).

### Agents you can point at that folder

| Agent | How you run it | What to know |
|---|---|---|
| Claude Code | Terminal, VS Code, JetBrains or desktop app [14] | Runs your commands. Reads a `CLAUDE.md` file with standing instructions. Keep it short (see the Caution page). |
| Codex CLI | `npm install -g @openai/codex`, then `codex` [8] | Default mode can edit the workspace and run routine commands but asks before leaving it. The sandbox can block network access, so `pip install` may need your approval [6, 8]. |
| Gemini CLI | `npm install -g @google/gemini-cli`, then `gemini` [22] | Asks before each command by default. An optional sandbox limits it to the project folder [22]. |
| Cursor | An editor with an agent panel | The agent runs terminal commands on your machine, optionally in a restricted sandbox [23]. |
| Antigravity | IDE, CLI or editor extension [19] | See above. |

For every local agent: work in one project folder, keep the source script as the master (L06), and have the agent write its output next to the script so you can open it.

## What to paste in, and how to get files out

| Route | Paste in | Get files out |
|---|---|---|
| ChatGPT or Claude chat | The prompt card, then the brief. Attach the script or reference file if the type is accepted. | Download links in the chat. Download immediately. Also ask for the full script as text. |
| Project (ChatGPT or Claude) | The prompt card as project instructions. Scripts and reference files as project files | Same as chat. Save each version under a new name. |
| Claude Code on the web, Codex cloud | The prompt card as the task, plus a repository that holds the script | The branch or pull request the agent produces. Download the STL from it. |
| Gemini managed agent | The prompt card as the input of an API call | Download from the environment through the API [18]. |
| Any local agent | The prompt card in the first message, or in the agent's instruction file | Files on your disk. |

## Starter prompt card

The two full starter prompts, for a cloud chat and for a local agent, are on the [home page](../README.md#for-humans) and in the README. The cards below are the short versions.

- **Build the part:** `prompts/01-prompt-card.md`
- **Review a finished part:** `prompts/02-review-pass.md`

Add these lines for a cloud sandbox, above the card:

```
Before you start, run these and show me the output: python --version, pip --version,
pip install cadquery trimesh, and a check for blender and openscad on the path.
Say which tools are missing and what you will use instead. Do not fake a missing tool.
Show the complete script in one code block every time you change it.
Export an STL and a 3MF, give each a version number in its name, and tell me where they are.
```

## Gotchas that apply everywhere

- **Sandboxes reset.** A chat sandbox or cloud session can expire while you are away, and the files go with it [3, 13]. Download as you go, and keep the script as well as the STL.
- **Packages go missing.** Each new session may need the installs again. Put them at the top of the script or in a setup script.
- **The web page hides the code.** Ask for the full script every time. If you cannot see the script you cannot rerun it, and a log of every command is the only way to judge the run (L169).
- **The report is not evidence.** An agent can say "watertight, 40.0 mm" without running anything (L124). Run the checks on the file yourself.
- **Units.** STL carries no units and slicers read millimetres (L15). Say "millimetres" in the brief.
- **Upload limits and file types.** An STL may be refused as a file type even though the size is fine. Zip it, or send the script that makes it.
- **Do not paste secrets.** Keys and logins do not belong in a prompt or a project file.
- **Nobody prints from the chat.** A person looks at the file and presses Start.

## Verify before printing

Do these on the exported file, on your own computer, after the agent says it is done. They come from stage 4 and stage 9.

1. **Open the saved file again** and run the checks on that, not on the object in the agent's memory (L130).
2. **Run the mesh gates in order:** watertight first, then winding, volume, body count and Euler number (L70, L75).
3. **Measure the size from the file** and compare it with the brief: target, measured, difference, pass or fail (L71). Use millimetres.
4. **Check wall thickness and thin features.** Nothing thinner than the nozzle. Widen thin features (L172).
5. **Slice by layer** and look for empty layers and pieces that start in mid-air (L74).
6. **Check clearances from a test plate,** not from the model. Hole and pin numbers come from a print, and small holes mesh narrow (L77, L91).
7. **Look at the geometry and the render separately.** A render can hide a wrong part (L121).
8. **Open the file in your slicer** and read the size it reports. Fix a unit mistake before you print.
9. **Ask for the report in three lists:** requested, verified, NOT verified. Confirm no print has happened (L122).
10. **A person decides to print.** Never let an agent start a print.

## Sources

All checked in Nov 2026. A source marked "third party" is not the vendor.

1. OpenAI Help, Uploading files and audio to ChatGPT: <https://help.openai.com/en/articles/8555545-uploading-files-and-audio-to-chatgpt>
2. OpenAI Help, Projects in ChatGPT: <https://help.openai.com/en/articles/10169521-projects-in-chatgpt>
3. OpenAI API, Code Interpreter: <https://developers.openai.com/api/docs/guides/tools-code-interpreter>
4. Simon Willison, ChatGPT Containers can now run bash, pip/npm install packages, and download files (Jan 2026, third party): <https://simonwillison.net/2026/jan/26/chatgpt-containers/>
5. Fastio, ChatGPT Code Interpreter file size limits and memory caps (third party, updated Oct 2026): <https://fast.io/resources/chatgpt-code-interpreter-file-size-limit/>
6. ChatGPT Learn, Sandbox: <https://learn.chatgpt.com/docs/sandboxing>
7. ChatGPT Learn, Cloud environments (Codex cloud): <https://learn.chatgpt.com/docs/environments/cloud-environments>
8. ChatGPT Learn, Codex CLI: <https://learn.chatgpt.com/docs/codex/cli>
9. Claude Help, Create and edit files with Claude: <https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude>
10. Claude Help, Upload files to Claude (updated July 2026): <https://support.claude.com/en/articles/8241126-upload-files-to-claude>
11. Claude API docs, Code execution tool: <https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool>
12. Claude Code docs, Use Claude Code in the cloud: <https://code.claude.com/docs/en/claude-code-on-the-web>
13. Claude Code docs, Configure cloud environments: <https://code.claude.com/docs/en/cloud-environments>
14. Claude Code docs, Overview: <https://code.claude.com/docs/en/overview>
15. Gemini Apps Help, Attach and analyze files: <https://support.google.com/gemini/answer/14903178>
16. Gemini API docs, Code execution: <https://ai.google.dev/gemini-api/docs/code-execution>
17. Gemini API docs, Antigravity agent and Agents overview: <https://aistudio.google.com/docs/antigravity-agent> and <https://aistudio.google.com/docs/agents>
18. Gemini API docs, Environments in managed agents: <https://aistudio.google.com/docs/agent-environment>
19. Antigravity docs, Get started: <https://antigravity.google/docs/getting-started/>
20. Antigravity docs, Choose a model: <https://antigravity.google/docs/models/>
21. Antigravity docs, Local models in the SDK: <https://antigravity.google/docs/sdk/local-models/>
22. Gemini CLI docs, Installation and Sandboxing: <https://geminicli.com/docs/get-started/installation/> and <https://geminicli.com/docs/cli/sandbox/>
23. Cursor docs, Terminal and Run modes: <https://cursor.com/docs/agent/tools/terminal> and <https://cursor.com/docs/agent/security/run-modes>
24. CadQuery docs, Installation: <https://cadquery.readthedocs.io/en/latest/installation.html>
25. Blender manual, Command line arguments: <https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html>
26. OpenSCAD user manual, Using OpenSCAD in a command line environment: <https://en.wikibooks.org/wiki/OpenSCAD_User_Manual/Using_OpenSCAD_in_a_command_line_environment>
27. The Verge, Google is bringing an Agent Mode to the Gemini app (May 2025): <https://www.theverge.com/news/670848/google-agent-mode-gemini-app-project-mariner-i-o-2025>
28. build123d documentation: <https://build123d.readthedocs.io/en/latest/>
29. ChatGPT Learn, Codex cloud (legacy) internet access: <https://learn.chatgpt.com/docs/cloud/internet-access>

## Claims not confirmed on a current vendor page (`tentative`)

- ChatGPT chat sandbox: whether `pip install` works, whether it has a GPU, how long a chat session lives, whether a project chat can run code, whether an STL can be uploaded.
- Claude and Gemini chats: whether an STL can be uploaded. Whether the Gemini app can run a CAD script at all.
- Any cloud sandbox: whether Blender, OpenSCAD or CadQuery is preinstalled. No vendor page lists them.
- Codex cloud: the internet-access page describes the legacy experience.
- Antigravity: that the IDE cannot use your own key or a local model (from a third-party write-up).
