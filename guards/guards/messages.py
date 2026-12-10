from . import config

DEFAULT_LANGUAGE = "en"

EN = {
    "default_owner": "your user",
    "config_unreadable": (
        "The guards' configuration ({path}) cannot be read ({detail}). "
        "While it stays like this, the rules that depend on it are not applied: fix it before going on."
    ),
    "write_without_path": (
        "`{tool}` writes a file, but the guards cannot tell which one from its input, "
        "so the rules about paths cannot check it. Confirm."
    ),
    "local_rule_unreadable": (
        "The local rule {path} cannot be loaded ({detail}). "
        "While it stays like this, the local rules are not applied: fix it before going on."
    ),
    "codex_ask_prefix": "This needs {owner}'s confirmation, and Codex cannot ask from a hook: ",
    "gh_api_write": "`gh api` call that writes (a method other than GET or HEAD, or with a body): it needs your confirmation.",
    "force_push": "Never force-push (not even --force-with-lease). If the remote branch has diverged, tell {owner}.",
    "push_all": "`git push --all` can push develop, main or epic branches. Confirm.",
    "push_protected": (
        "Direct push to {branches}: the standing push authorization only covers the change's branch. "
        "Confirm that you really want to push to this branch."
    ),
    "add_all": "Don't use `git add -A` or `git add .`: add explicit paths and review `git diff --staged` before the commit.",
    "no_verify": (
        "Don't skip Git hooks with `--no-verify` or `-n`: they are the barriers for gitleaks, "
        "local rules and comments. If a hook blocks, fix what it points at or tell {owner}."
    ),
    "branch_switch": (
        "Don't switch the branch of the worktree the session started in. Create a worktree for the change: "
        "`taxilane new <id>` (or `--fix`), or `taxilane new <id> --from <base>`."
    ),
    "comments_added": (
        "This commit adds lines that look like comments, and the rule is not to add comments to code:\n"
        "{found}\n"
        "Remove them and commit again. If they are false positives (URLs, directives, text inside "
        "strings), repeat the same commit: this notice is shown only once for these lines."
    ),
    "location": "Repository: {path} (branch {branch})",
    "location_remote": "Repository: {repo}",
    "pr_assignee": "Every pull request is opened assigned to {owner}: add `--assignee {assignee}`.",
    "pr_behind": (
        "The branch is {behind} commit(s) behind origin/{base}. Bring them in (rebase or merge, as the "
        "project does), resolve conflicts and re-run the tests before opening the pull request."
    ),
    "pr_checkout": (
        "`gh pr checkout` switches the branch of the session's worktree. Review the PR with `gh pr diff`/`gh pr view`, "
        "or create a worktree for its branch (`taxilane new --branch <branch> --fetch`)."
    ),
    "loose_herdr": (
        "Agents that are not read-only are opened with Taxilane and Herdr: "
        "`taxilane new <id>` (or `--fix`) and `taxilane open <id> --herdr`, and the task is "
        "sent with a message between agents. Never `herdr workspace create` or `herdr agent start`."
    ),
    "herdr_typing": (
        "Don't type into another session's terminal (`herdr pane send-text`/`send-keys`/`run`): "
        "send it a message between agents."
    ),
    "herdr_plugin": (
        "`herdr plugin {subcommand}` changes {owner}'s real Herdr. "
        "Confirm (and keep the command that undoes it at hand)."
    ),
    "worktree_clean": "`{program} clean --yes` removes merged worktrees. Confirm.",
    "brew_write": "`brew {subcommand}` changes the tools installed on this machine. Confirm.",
    "mail_links": (
        "The Gmail connector wraps links in a Google redirect "
        "(https://www.google.com/url?q=...) when it saves or sends, and the email would go out with them broken. "
        "Emails with links are written and sent from Gmail with Claude in Chrome: "
        "create or open the draft at mail.google.com, type or replace the links by hand in the editor, "
        "zoom in to check they look clean, send after {owner}'s confirmation and verify it shows up in Sent. "
        "A draft without links can be created with the connector and get its links in Chrome afterwards."
    ),
    "memory_write": (
        "Claude Code's memory (`~/.claude/projects/*/memory/`) is not used. Facts and conventions go in the "
        "repo: the project's `AGENTS.md`/`CLAUDE.md`, `README.md` or the change's `design.md`; "
        "cross-project guidance, in `~/AGENTS.md`."
    ),
    "subagent_not_allowed": (
        "Agents that are not read-only are opened with Taxilane and Herdr: "
        "`taxilane new <id>` (or `--fix`) and `taxilane open <id> --herdr`, and the task is "
        "sent with ListAgents + SendMessage. The only subagents allowed, without isolation, are: {allowed}."
    ),
}

ES = {
    "default_owner": "tu usuario",
    "config_unreadable": (
        "La configuración de las guardas ({path}) no se puede leer ({detail}). "
        "Mientras siga así, las reglas que dependen de ella no se aplican: arréglala antes de continuar."
    ),
    "write_without_path": (
        "`{tool}` escribe un archivo, pero las guardas no pueden saber cuál por su entrada, "
        "así que las reglas sobre rutas no pueden comprobarlo. Confirma."
    ),
    "local_rule_unreadable": (
        "La regla local {path} no se puede cargar ({detail}). "
        "Mientras siga así, las reglas locales no se aplican: arréglala antes de continuar."
    ),
    "codex_ask_prefix": "Necesita la confirmación de {owner}, y Codex no puede preguntar desde un hook: ",
    "gh_api_write": "`gh api` que escribe (método distinto de GET o HEAD, o con cuerpo): necesita tu confirmación.",
    "force_push": "Nunca se hace force-push (ni --force-with-lease). Si la rama remota ha divergido, díselo a {owner}.",
    "push_all": "`git push --all` puede empujar develop, main o ramas de épica. Confirma.",
    "push_protected": (
        "Push directo a {branches}: la autorización permanente de push solo cubre "
        "la rama del cambio. Confirma si de verdad quieres empujar a esta rama."
    ),
    "add_all": "No uses `git add -A` ni `git add .`: añade rutas explícitas y revisa `git diff --staged` antes del commit.",
    "no_verify": (
        "No te saltes los hooks de Git con `--no-verify` ni `-n`: son las barreras de gitleaks, "
        "de las reglas locales y de los comentarios. Si un hook bloquea, arregla lo que señala "
        "o díselo a {owner}."
    ),
    "branch_switch": (
        "No cambies la rama del worktree en el que arrancó la sesión. Crea un worktree para el cambio: "
        "`taxilane new <id>` (o `--fix`), o `taxilane new <id> --from <base>`."
    ),
    "comments_added": (
        "Este commit añade líneas que parecen comentarios, y la regla es no añadir comentarios al código:\n"
        "{found}\n"
        "Quítalos y vuelve a hacer el commit. Si son falsos positivos (URLs, directivas, texto dentro de "
        "cadenas), repite el mismo commit: este aviso solo se muestra una vez para estas líneas."
    ),
    "location": "Repositorio: {path} (rama {branch})",
    "location_remote": "Repositorio: {repo}",
    "pr_assignee": "Todo pull request se abre asignado a {owner}: añade `--assignee {assignee}`.",
    "pr_behind": (
        "La rama va {behind} commit(s) por detrás de origin/{base}. Tráelos (rebase o merge según el "
        "proyecto), resuelve conflictos y vuelve a pasar los tests antes de abrir el pull request."
    ),
    "pr_checkout": (
        "`gh pr checkout` cambia la rama del worktree de la sesión. Revisa el PR con `gh pr diff`/`gh pr view`, "
        "o crea un worktree para su rama (`taxilane new --branch <rama> --fetch`)."
    ),
    "loose_herdr": (
        "Los agentes que no son de solo lectura se abren con Taxilane y Herdr: "
        "`taxilane new <id>` (o `--fix`) y `taxilane open <id> --herdr`, y la tarea se "
        "le envía con un mensaje entre agentes. Nunca `herdr workspace create` ni `herdr agent start`."
    ),
    "herdr_typing": (
        "No escribas en el terminal de otra sesión (`herdr pane send-text`/`send-keys`/`run`): "
        "envíale un mensaje entre agentes."
    ),
    "herdr_plugin": (
        "`herdr plugin {subcommand}` modifica el Herdr real de {owner}. "
        "Confirma (y ten a mano el comando que lo deshace)."
    ),
    "worktree_clean": "`{program} clean --yes` elimina worktrees fusionados. Confirma.",
    "brew_write": "`brew {subcommand}` modifica las herramientas instaladas en este equipo. Confirma.",
    "mail_links": (
        "El conector de Gmail envuelve los enlaces en una redirección de Google "
        "(https://www.google.com/url?q=...) al guardar o enviar, y el correo saldría con ellos rotos. "
        "Los correos con enlaces se redactan y envían desde Gmail con Claude in Chrome: "
        "crea o abre el borrador en mail.google.com, escribe o sustituye los enlaces a mano en el editor, "
        "comprueba con zoom que se ven limpios, envía tras la confirmación de {owner} y verifica que aparece en Enviados. "
        "Un borrador sin enlaces se puede crear con el conector y añadirle los enlaces después en Chrome."
    ),
    "memory_write": (
        "No se usa la memoria de Claude Code (`~/.claude/projects/*/memory/`). Los hechos y convenciones van al "
        "repo: `AGENTS.md`/`CLAUDE.md` del proyecto, `README.md` o el `design.md` del cambio; lo transversal, a `~/AGENTS.md`."
    ),
    "subagent_not_allowed": (
        "Los agentes que no son de solo lectura se abren con Taxilane y Herdr: "
        "`taxilane new <id>` (o `--fix`) y `taxilane open <id> --herdr`, y la tarea se "
        "le envía con ListAgents + SendMessage. Como subagentes solo se permiten, sin aislamiento: {allowed}."
    ),
}

CATALOGS = {"en": EN, "es": ES}


def language():
    try:
        chosen = config.current().language
    except config.ConfigError:
        return DEFAULT_LANGUAGE
    return chosen if chosen in CATALOGS else DEFAULT_LANGUAGE


def text(key, **values):
    return CATALOGS[language()][key].format(**values)



def owner():
    try:
        configured = config.current().owner
    except config.ConfigError:
        configured = None
    return configured or text("default_owner")
