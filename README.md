# model3d skill
Install the folder:
- Claude app: upload model3d.zip in the Skills settings.
- Claude Code: ~/.claude/skills/model3d
- opencode: ~/.config/opencode/skills/model3d
- ChatGPT or other chats: add SKILL.md and references/ as project files/instructions.

On the machine that does the modeling:

    bash scripts/setup.sh
    mkdir -p ~/model3d-out
    python3 "${XDG_DATA_HOME:-$HOME/.local/share}/local-commander/connect.py" \
      --allow-shell --image-root "$HOME/model3d-out" https://local-commander.davlug3.workers.dev

The Python that runs connect.py needs Pillow for image previews.
Test:

    cp /path/to/model3d/examples/mug.json ~/model3d-out/
    cd ~/model3d-out && ~/.model3d/bin/python /path/to/model3d/scripts/build.py mug.json
