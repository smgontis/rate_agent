
Directory structure:
└── copilotkit-opengenerativeui/
    ├── README.md
    ├── CLAUDE.md
    ├── CODE_OF_CONDUCT.md
    ├── CONTRIBUTING.md
    ├── LICENSE
    ├── Makefile
    ├── package.json
    ├── pnpm-workspace.yaml
    ├── render.yaml
    ├── turbo.json
    ├── .dockerignore
    ├── .env.example
    ├── apps/
    │   ├── agent/
    │   │   ├── langgraph.json
    │   │   ├── main.py
    │   │   ├── pyproject.toml
    │   │   ├── skills/
    │   │   │   ├── advanced-visualization/
    │   │   │   │   └── SKILL.md
    │   │   │   ├── master-playbook/
    │   │   │   │   └── SKILL.md
    │   │   │   └── svg-diagrams/
    │   │   │       └── SKILL.md
    │   │   └── src/
    │   │       ├── bounded_memory_saver.py
    │   │       ├── db.csv
    │   │       ├── form.py
    │   │       ├── plan.py
    │   │       ├── query.py
    │   │       ├── templates.py
    │   │       └── todos.py
    │   ├── app/
    │   │   ├── eslint.config.mjs
    │   │   ├── next.config.ts
    │   │   ├── package.json
    │   │   ├── postcss.config.mjs
    │   │   ├── tsconfig.json
    │   │   └── src/
    │   │       ├── app/
    │   │       │   ├── globals.css
    │   │       │   ├── layout.tsx
    │   │       │   ├── page.tsx
    │   │       │   ├── api/
    │   │       │   │   ├── copilotkit/
    │   │       │   │   │   └── route.ts
    │   │       │   │   ├── health/
    │   │       │   │   │   └── route.ts
    │   │       │   │   └── pick/
    │   │       │   │       ├── route.ts
    │   │       │   │       ├── store.ts
    │   │       │   │       └── ip/
    │   │       │   │           └── route.ts
    │   │       │   └── pick/
    │   │       │       └── page.tsx
    │   │       ├── components/
    │   │       │   ├── desktop-tip-modal.tsx
    │   │       │   ├── explainer-cards.tsx
    │   │       │   ├── tool-rendering.tsx
    │   │       │   ├── demo-gallery/
    │   │       │   │   ├── category-filter.tsx
    │   │       │   │   ├── demo-card.tsx
    │   │       │   │   ├── demo-data.ts
    │   │       │   │   ├── grid-icon.tsx
    │   │       │   │   └── index.tsx
    │   │       │   ├── example-layout/
    │   │       │   │   └── index.tsx
    │   │       │   ├── generative-ui/
    │   │       │   │   ├── export-overlay.tsx
    │   │       │   │   ├── export-utils.ts
    │   │       │   │   ├── idiomorph-inline.ts
    │   │       │   │   ├── meeting-time-picker.tsx
    │   │       │   │   ├── plan-card.tsx
    │   │       │   │   ├── widget-renderer.tsx
    │   │       │   │   └── charts/
    │   │       │   │       ├── bar-chart.tsx
    │   │       │   │       ├── config.ts
    │   │       │   │       └── pie-chart.tsx
    │   │       │   ├── qr-modal/
    │   │       │   │   └── index.tsx
    │   │       │   └── template-library/
    │   │       │       ├── index.tsx
    │   │       │       ├── seed-templates.ts
    │   │       │       ├── template-card.tsx
    │   │       │       └── template-chip.tsx
    │   │       ├── hooks/
    │   │       │   ├── index.ts
    │   │       │   ├── use-example-suggestions.tsx
    │   │       │   ├── use-generative-ui-examples.tsx
    │   │       │   └── use-theme.tsx
    │   │       └── lib/
    │   │           └── a2ui-theme.css
    │   └── mcp/
    │       ├── README.md
    │       ├── Dockerfile
    │       ├── package.json
    │       ├── tsconfig.json
    │       ├── .dockerignore
    │       ├── .env.example
    │       ├── skills/
    │       │   ├── agent-skills-vol2.txt
    │       │   ├── master-agent-playbook.txt
    │       │   └── svg-diagram-skill.txt
    │       └── src/
    │           ├── index.ts
    │           ├── renderer.ts
    │           ├── server.ts
    │           ├── skills.ts
    │           └── stdio.ts
    ├── docker/
    │   └── Dockerfile.app
    ├── docs/
    │   ├── README.md
    │   ├── agent-state.md
    │   ├── agent-tools.md
    │   ├── architecture.md
    │   ├── bring-to-your-app.md
    │   ├── deployment.md
    │   ├── generative-ui.md
    │   ├── getting-started.md
    │   ├── human-in-the-loop.md
    │   └── mcp-integration.md
    ├── .chalk/
    │   ├── plans/
    │   │   └── demo-gallery.md
    │   └── reviews/
    │       └── sessions/
    │           └── open-generative-ui/
    │               ├── handoff.md
    │               └── self.findings.md
    └── .github/
        └── workflows/
            └── ci.yml

FILE: README.md
================================================
# Open Generative UI

An open-source showcase for building rich, interactive AI-generated UI with [CopilotKit](https://copilotkit.ai) and [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview). Ask the agent to visualize algorithms, create 3D animations, render charts, or generate interactive diagrams — all rendered as live HTML/SVG inside a sandboxed iframe.

https://github.com/user-attachments/assets/ed28c734-e54e-4412-873f-4801da544a7f

https://github.com/user-attachments/assets/ba7db70d-07c0-49af-b221-f962f30245e2

## What It Does

The agent produces **generative UI** — not just text responses, but fully interactive visual components:

- **Algorithm visualizations** — binary search, BFS vs DFS, sorting algorithms
- **3D animations** — interactive WebGL/CSS3D scenes
- **Charts & diagrams** — pie charts, bar charts, network diagrams
- **Interactive widgets** — forms, simulations, math plots

All visuals are rendered in sandboxed iframes with automatic light/dark theming, progressive reveal animations, and responsive sizing.

## Quick Start

```bash
make setup    # Install deps + create .env template
# Edit apps/agent/.env with your real OpenAI API key
make dev      # Start all services
```

> **Strong models required.** Generative UI demands high-capability models that can produce complex, well-structured HTML/SVG in a single pass. Set `LLM_MODEL` in your `.env` to one of:
>
> | Model | Provider |
> |-------|----------|
> | `gpt-5.4` / `gpt-5.4-pro` | OpenAI |
> | `claude-opus-4-6` | Anthropic |
> | `gemini-3.1-pro` | Google |
>
> Smaller or weaker models will produce broken layouts, missing interactivity, or incomplete visualizations.

- **App**: http://localhost:3000
- **Agent**: http://localhost:8123

### Available Commands

| Command | Description |
|---------|-------------|
| `make setup` | Install all dependencies and create `.env` template |
| `make dev` | Start all services (frontend + agent + mcp) |
| `make dev-app` | Start Next.js frontend only |
| `make dev-agent` | Start LangGraph agent only |
| `make dev-mcp` | Start MCP server only |
| `make build` | Build all apps |
| `make lint` | Lint all apps |
| `make clean` | Clean build artifacts |
| `make help` | Show all available commands |

You can also use `pnpm` directly (`pnpm dev`, `pnpm dev:app`, `pnpm dev:agent`, etc.).

## MCP Server (Self-Hosted)

The repo includes a standalone [Model Context Protocol](https://modelcontextprotocol.io) server that exposes the design system, skill instructions, and an HTML document assembler to any MCP-compatible client — including Claude Desktop, Claude Code, and Cursor.

### What it provides

- **`assemble_document` tool** — wraps HTML fragments with the full design system CSS and bridge JS, returning an iframe-ready document
- **Skill resources** — browse and read skill instruction documents (`skills://list`, `skills://{name}`)
- **Prompt templates** — pre-composed prompts for widgets, SVG diagrams, and advanced visualizations

### Claude Desktop (stdio)

Add to your Claude Desktop config (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "open-generative-ui": {
      "command": "node",
      "args": ["dist/stdio.js"],
      "cwd": "/path/to/apps/mcp"
    }
  }
}
```

### Claude Code / HTTP clients

```bash
# Start the HTTP server
cd apps/mcp && pnpm dev
```

Add to `.mcp.json`:

```json
{
  "openGenerativeUI": {
    "url": "http://localhost:3100/mcp"
  }
}
```

See [apps/mcp/README.md](apps/mcp/README.md) for full configuration, Docker deployment, and API reference.

## Architecture

Turborepo monorepo with three packages:

```
apps/
├── app/       Next.js 16 frontend (CopilotKit v2, React 19, Tailwind 4)
├── agent/     Deep Agent (deepagents + CopilotKit middleware, skills-based)
└── mcp/       Standalone MCP server (design system + skills + document assembler)
```

### Deep Agent + Skills

The agent backend uses [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) (`create_deep_agent`) with a skills-based architecture. Instead of injecting all visualization instructions into the system prompt, skills are defined as `SKILL.md` files in `apps/agent/skills/` and loaded on-demand via progressive disclosure:

```
apps/agent/skills/
├── advanced-visualization/SKILL.md   # UI mockups, dashboards, Chart.js, generative art
├── master-playbook/SKILL.md          # Response philosophy, decision trees, narration patterns
└── svg-diagrams/SKILL.md             # SVG generation rules, component patterns, diagram types
```

Deep agents also provide built-in planning (`write_todos`), filesystem tools, and sub-agent support.

### How It Works

1. **User sends a prompt** via the CopilotKit chat UI
2. **Deep agent decides** whether to respond with text, call a tool, or render a visual component — consulting relevant skills as needed
3. **`widgetRenderer`** — a frontend `useComponent` hook — receives the agent's HTML and renders it in a sandboxed iframe
4. **Skeleton loading** shows while the iframe loads, then content fades in smoothly
5. **ResizeObserver** inside the iframe reports content height back to the parent for seamless auto-sizing

### Key CopilotKit Patterns

| Pattern | Hook | Example |
|---------|------|---------|
| Generative UI | `useComponent` | Pie charts, bar charts, widget renderer |
| Frontend tools | `useFrontendTool` | Theme toggle |
| Human-in-the-loop | `useHumanInTheLoop` | Meeting scheduler |
| Default tool render | `useDefaultRenderTool` | Tool execution status |

## Decision Matrix — Picking the Right Visual

| User asks about...          | Output type              | Technology          |
|-----------------------------|--------------------------|---------------------|
| How X works (physical)      | Illustrative diagram     | SVG                 |
| How X works (abstract)      | Interactive explainer    | HTML + inline SVG   |
| Process / steps             | Flowchart                | SVG                 |
| Architecture / containment  | Structural diagram       | SVG                 |
| Database schema / ERD       | Relationship diagram     | Mermaid             |
| Trends over time            | Line chart               | Chart.js            |
| Category comparison         | Bar chart                | Chart.js            |
| Part of whole               | Doughnut chart           | Chart.js            |
| KPIs / metrics              | Dashboard                | HTML metric cards   |
| Design a UI                 | Mockup                   | HTML                |
| Choose between options      | Comparison cards         | HTML grid           |
| Cyclic process              | Step-through             | HTML stepper        |
| Physics / math              | Simulation               | Canvas + JS         |
| Function / equation         | Plotter                  | SVG + JS            |
| Data exploration            | Sortable table           | HTML + JS           |
| Creative / decorative       | Art / illustration       | SVG                 |
| 3D visualization            | 3D scene                 | Three.js            |
| Music / audio               | Synthesizer              | Tone.js             |
| Network / graph             | Force layout             | D3.js               |
| Quick factual answer        | Plain text               | None                |
| Code solution               | Code block               | None                |
| Emotional support           | Warm text                | None                |

## Tech Stack

Next.js 16, React 19, Tailwind CSS 4, LangChain Deep Agents, LangGraph, CopilotKit v2, Turborepo, Recharts

## Star History

<a href="https://www.star-history.com/?repos=CopilotKit%2FOpenGenerativeUI&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=CopilotKit/OpenGenerativeUI&type=date&theme=dark&legend=bottom-right" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=CopilotKit/OpenGenerativeUI&type=date&legend=bottom-right" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=CopilotKit/OpenGenerativeUI&type=date&legend=bottom-right" />
 </picture>
</a>

## License

MIT



================================================
FILE: CLAUDE.md
================================================
# CopilotKit + LangGraph Todo Demo

## Purpose

This repository serves as both a **showcase** and **template** for building AI agents with CopilotKit and LangGraph. It demonstrates how CopilotKit can drive interactive UI beyond just chat, using a **collaborative todo list** as the primary example.

**Target audience:** Developers evaluating CopilotKit or starting new projects with AI agents.

## Core Concept

The todo list demonstrates **agent-driven UI** where:
- The agent can manipulate application state (adding todos, updating status, organizing tasks)
- Users can interact with the same state (editing titles, checking off tasks, deleting todos)
- Both agent and user changes update the same shared state
- The UI reactively updates based on agent state changes

This uses CopilotKit's **v2 agent state pattern** where state lives in the agent and syncs to the frontend.

## Architecture

This is a **Turborepo monorepo** with three apps:

### Repository Structure

```
apps/
├── app/                         # Next.js frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx        # Main page - wires up all components
│   │   │   └── api/copilotkit/ # CopilotKit API route
│   │   ├── components/
│   │   │   ├── canvas/         # Todo list UI
│   │   │   │   ├── index.tsx   # Canvas container
│   │   │   │   ├── todo-list.tsx    # Todo list with columns
│   │   │   │   ├── todo-column.tsx  # Column (pending/completed)
│   │   │   │   └── todo-card.tsx    # Individual todo card
│   │   │   ├── example-layout/ # Layout: chat + canvas side-by-side
│   │   │   └── generative-ui/  # Example generative UI components
│   │   └── hooks/
│   │       ├── use-generative-ui-examples.tsx  # Example CopilotKit patterns
│   │       └── use-example-suggestions.tsx     # Chat suggestions
├── agent/                       # LangGraph Python agent
│   ├── main.py                  # Agent entry point
│   └── src/
│       ├── todos.py             # Todo tools and state schema
│       └── query.py             # Example data query tool
└── mcp/                         # MCP (Model Context Protocol) integration
```

## Key Pattern: Agent State with CopilotKit v2

The todo list uses **CopilotKit v2's agent state pattern** where state lives in the agent backend and syncs bidirectionally with the frontend.

### How It Works

1. **Agent defines state schema and tools** (Python)
   ```python
   # apps/agent/src/todos.py
   class Todo(TypedDict):
       id: str
       title: str
       description: str
       emoji: str
       status: Literal["pending", "completed"]

   class AgentState(TypedDict):
       todos: list[Todo]

   @tool
   def manage_todos(todos: list[Todo], runtime: ToolRuntime) -> Command:
       """Manage the current todos."""
       return Command(update={"todos": todos, ...})
   ```

2. **Frontend reads from agent state**
   ```typescript
   // apps/app/src/components/canvas/index.tsx
   const { agent } = useAgent();

   return (
     <TodoList
       todos={agent.state?.todos || []}
       onUpdate={(updatedTodos) => agent.setState({ todos: updatedTodos })}
       isAgentRunning={agent.isRunning}
     />
   );
   ```

3. **User interactions update agent state**
   ```typescript
   // User clicks checkbox → frontend calls agent.setState()
   const toggleStatus = (todo) => {
     const updated = todos.map(t =>
       t.id === todo.id ? { ...t, status: t.status === "completed" ? "pending" : "completed" } : t
     );
     agent.setState({ todos: updated });
   };
   ```

4. **Agent can manipulate state via tools**
   - The agent calls `manage_todos` tool to update the todo list
   - Both user and agent changes update the same `agent.state.todos`
   - Frontend automatically re-renders when state changes

### Why This Pattern?

- **Single source of truth**: State lives in the agent, not duplicated in frontend
- **Bidirectional sync**: User changes → agent state, Agent changes → UI update
- **Simple**: No need for separate frontend state management
- **Observable**: Agent has full visibility into state changes

## Implementation Details

### Agent Backend

**Agent Definition** (`apps/agent/main.py`):
```python
from langchain.agents import create_agent
from copilotkit import CopilotKitMiddleware
from src.todos import todo_tools, AgentState

agent = create_agent(
    model="gpt-5.2",
    tools=[*todo_tools, ...],  # manage_todos, get_todos
    middleware=[CopilotKitMiddleware()],
    state_schema=AgentState,  # Defines state shape
    system_prompt="You are a helpful assistant..."
)
```

**Todo Tools** (`apps/agent/src/todos.py`):
```python
@tool
def manage_todos(todos: list[Todo], runtime: ToolRuntime) -> Command:
    """Manage the current todos."""
    # Ensure todos have unique IDs
    for todo in todos:
        if "id" not in todo or not todo["id"]:
            todo["id"] = str(uuid.uuid4())

    # Update agent state
    return Command(update={
        "todos": todos,
        "messages": [ToolMessage(...)]
    })

@tool
def get_todos(runtime: ToolRuntime):
    """Get the current todos."""
    return runtime.state.get("todos", [])
```

### Frontend

**Canvas Component** (`apps/app/src/components/canvas/index.tsx`):
```typescript
export function Canvas() {
  const { agent } = useAgent();  // CopilotKit v2 hook

  return (
    <div className="h-full p-8 bg-gray-50">
      <TodoList
        // Read state from agent
        todos={agent.state?.todos || []}
        // Update state in agent
        onUpdate={(updatedTodos) => agent.setState({ todos: updatedTodos })}
        // React to agent execution
        isAgentRunning={agent.isRunning}
      />
    </div>
  );
}
```

**Todo List** (`apps/app/src/components/canvas/todo-list.tsx`):
```typescript
export function TodoList({ todos, onUpdate, isAgentRunning }: TodoListProps) {
  const toggleStatus = (todo: Todo) => {
    const updated = todos.map((t) =>
      t.id === todo.id
        ? { ...t, status: t.status === "completed" ? "pending" : "completed" }
        : t
    );
    onUpdate(updated);  // Calls agent.setState()
  };

  const addTodo = () => {
    const newTodo = { id: crypto.randomUUID(), ... };
    onUpdate([...todos, newTodo]);
  };

  return (
    <div className="flex gap-8">
      <TodoColumn title="To Do" todos={pendingTodos} onAddTodo={addTodo} ... />
      <TodoColumn title="Done" todos={completedTodos} ... />
    </div>
  );
}
```

### How State Flows

1. **User adds/edits todo** → Frontend calls `agent.setState({ todos: [...] })`
2. **Agent state updates** → CopilotKit syncs to backend
3. **Agent observes change** → Can respond via `manage_todos` tool
4. **Agent modifies todos** → Calls `manage_todos` tool
5. **State syncs to frontend** → `agent.state.todos` updates
6. **UI re-renders** → React sees new state and updates display

**Key insight**: State lives in the agent, frontend just reads/writes to it via CopilotKit hooks.

## Tech Stack

- **Frontend**: Next.js 16, React 19, TailwindCSS 4
- **Agent**: LangGraph (Python), OpenAI GPT-5.2
- **CopilotKit**: React hooks for agent integration (v2)
- **Monorepo**: Turborepo with pnpm workspaces
- **Other**: MCP (Model Context Protocol) integration, Recharts for generative UI examples

## Development

This is a Turborepo monorepo using pnpm workspaces.

```bash
# Install dependencies (all apps)
pnpm install

# Start all apps (app, agent, mcp)
pnpm dev

# Start individually
pnpm dev:app    # Next.js frontend on port 3000
pnpm dev:agent  # LangGraph agent on port 8123
pnpm dev:mcp    # MCP server

# Build all apps
pnpm build

# Lint all apps
pnpm lint
```

### Environment Setup

```bash
# Set OpenAI API key for the agent
echo 'OPENAI_API_KEY=your-key-here' > apps/agent/.env
```

## Design Principles

1. **Simple over complex** - The todo list is intentionally simple and focused
2. **CopilotKit v2 patterns** - Uses modern agent state management
3. **Template-first** - Code is meant to be forked and extended
4. **Showcasing agent-driven UI** - Demonstrates AI manipulating application state beyond chat

## Future Enhancements

Possible extensions to demonstrate more CopilotKit capabilities:
- Todo categories/tags/priorities
- Agent-driven task organization (auto-categorize, suggest priorities)
- Due dates and reminders
- Subtasks and dependencies
- Export/import todo lists
- Undo/redo with state history
- Real-time collaboration

---

## Key Takeaways for Developers

**State Management Pattern**: This app uses CopilotKit v2's agent state pattern where:
- State is defined in the agent backend (Python TypedDict)
- Frontend reads via `agent.state.todos`
- Frontend writes via `agent.setState({ todos: ... })`
- Agent can modify state via tools (`manage_todos`)
- Changes sync bidirectionally automatically

**When extending this template**:
- Define state schema in the agent (`AgentState`)
- Create tools that manipulate state via `Command(update={...})`
- Use `useAgent()` hook in frontend to read/write state
- Let CopilotKit handle the sync - no manual state management needed

This pattern works great for **agent-driven applications** where the AI needs to manipulate structured application state, not just chat.



================================================
FILE: CODE_OF_CONDUCT.md
================================================
# Code of Conduct for Open Generative UI

## Table of Contents

1. [Statement of Purpose](#statement-of-purpose)
2. [Community Values](#community-values)
3. [Expected Behavior](#expected-behavior)
4. [Unacceptable Behavior](#unacceptable-behavior)
5. [Procedures for Reporting and Resolving Issues](#procedures-for-reporting-and-resolving-issues)
6. [Consequences of Unacceptable Behavior](#consequences-of-unacceptable-behavior)
7. [Scope](#scope)
8. [Acknowledgments](#acknowledgments)
9. [Get Involved](#get-involved)

---

## 1. Statement of Purpose

Open Generative UI is an open-source showcase and template for building rich, interactive AI-generated UI with [CopilotKit](https://copilotkit.ai) and [LangGraph](https://langchain-ai.github.io/langgraph/). As part of the CopilotKit ecosystem, our Code of Conduct aims to foster a collaborative, respectful, and innovative community that empowers contributors and users alike. By adhering to this code, we can ensure that our community thrives and remains a welcoming space for everyone.

---

## 2. Community Values

At CopilotKit, we prioritize the following values:

| **Value**         | **Description**                                                                                            |
| ----------------- | ---------------------------------------------------------------------------------------------------------- |
| **Inclusivity**   | We embrace diverse backgrounds and perspectives, enhancing our collective work.                            |
| **Collaboration** | We believe in teamwork and encourage open communication and mutual support.                                |
| **Respect**       | We treat everyone with kindness and respect, fostering an environment where contributions are valued.      |
| **Innovation**    | We encourage creative thinking and experimentation, supporting initiatives that drive our project forward. |

---

## 3. Expected Behavior

As a participant in the CopilotKit community, you are expected to:

- **Be Respectful and Inclusive**: Treat all individuals with respect and kindness, regardless of their background, identity, or experience level.
- **Communicate Constructively**: Engage in discussions that are constructive, focusing on ideas and solutions rather than personal opinions.
- **Welcome Collaboration**: Actively seek out diverse viewpoints and be open to feedback that can improve our projects.
- **Support Others**: Offer help to fellow contributors, especially newcomers, and encourage a culture of mentorship.
- **Practice Empathy**: Consider the feelings and experiences of others, striving to create an understanding environment.

---

## 4. Unacceptable Behavior

The following behaviors are considered unacceptable within our community:

| **Behavior Type**    | **Description**                                                                                                                           |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| **Harassment**       | Any form of harassment, including offensive comments, intimidation, or unwanted attention.                                                |
| **Discrimination**   | Actions or comments that discriminate based on race, ethnicity, gender, sexual orientation, disability, age, or any other characteristic. |
| **Personal Attacks** | Engaging in personal insults or derogatory remarks directed at individuals or groups.                                                     |
| **Disruption**       | Disrupting discussions, meetings, or community spaces, hindering constructive dialogue.                                                   |
| **Invasive Actions** | Unwanted physical contact or any other form of unwanted attention.                                                                        |

---

## 5. Procedures for Reporting and Resolving Issues

If you witness or experience unacceptable behavior, we encourage you to take the following steps:

1. **Identify the Incident**: Clearly identify the nature of the unacceptable behavior and gather any evidence, such as screenshots or messages.

2. **Report the Incident**: Reach out to a project maintainer or designated community leader through direct message or email. Include detailed information about the incident, such as:
   - Names of those involved (if known)
   - Dates and times of the incident
   - Context surrounding the behavior
   - Any relevant evidence

3. **Documentation**: Keep a record of your report and any responses received to ensure a transparent resolution process.

4. **Confidentiality**: All reports will be treated confidentially. Personal information will only be shared with those involved in the resolution process.

5. **Follow-Up**: You can request updates on the status of your report and any actions taken.

---

## 6. Consequences of Unacceptable Behavior

Consequences for violating the Code of Conduct will be determined based on the severity and frequency of the behavior. Potential consequences include:

| **Consequences**         | **Description**                                                                             |
| ------------------------ | ------------------------------------------------------------------------------------------- |
| **Verbal Warning**       | A private discussion addressing the behavior.                                               |
| **Written Warning**      | A formal notice outlining the behavior and expected changes.                                |
| **Temporary Suspension** | A temporary ban from contributing to the project or participating in community discussions. |
| **Permanent Removal**    | A permanent ban for severe violations or repeated offenses.                                 |

---

## 7. Scope

This Code of Conduct applies to all participants in the CopilotKit community, including contributors, maintainers, and users, both online and offline. It encompasses interactions in the following areas:

- GitHub discussions and issues on the [open-generative-ui](https://github.com/CopilotKit/open-generative-ui) repository
- The broader [CopilotKit Discord](https://discord.gg/6dffbvGU3D)
- Community meetings and events
- Social media platforms
- Any other official channels related to CopilotKit

---

## 8. Acknowledgments

This Code of Conduct is adapted from the [CopilotKit Code of Conduct](https://github.com/CopilotKit/CopilotKit/blob/main/CODE_OF_CONDUCT.md) and draws inspiration from various open-source communities dedicated to inclusivity and respect. We appreciate their efforts in creating positive environments and strive to uphold similar standards in our community. Your feedback is always welcome to improve our Code of Conduct and practices.

---

## 9. Get Involved

We invite you to contribute to Open Generative UI! Whether through code, documentation, or community engagement, your participation is invaluable. For more information on how to contribute, please check our [Contributing Guide](./CONTRIBUTING.md).

Thank you for being part of the CopilotKit community! Together, we can build a safe, respectful, and innovative space for all.



================================================
FILE: CONTRIBUTING.md
================================================
# Contributing to Open Generative UI

⭐ Thank you for your interest in contributing!!

Here's how you can contribute to this repository.

## How can I contribute?

**Please reach out to us first before starting any significant work on new or existing features.**

We love community contributions! That said, we want to make sure we're all on the same page before you start.
Investing a lot of time and effort just to find out it doesn't align with the project feels awful, and we don't want that to happen.
It also helps to make sure the work you're planning isn't already in progress.

Please file an issue first: [https://github.com/CopilotKit/OpenGenerativeUI/issues](https://github.com/CopilotKit/OpenGenerativeUI/issues)
Or, reach out to us on Discord: https://discord.com/invite/6dffbvGU3D

Ready to contribute but seeking guidance? Reach out to us directly on [Discord](https://discord.gg/6dffbvGU3D) for immediate assistance! Alternatively, you're welcome to raise an issue and one of our dedicated maintainers will promptly steer you in the right direction!

## Found a bug?

If you find a bug in the source code, you can help us by [submitting an issue](https://github.com/CopilotKit/OpenGenerativeUI/issues/new) to our GitHub Repository. Even better, you can submit a Pull Request with a fix.

## Missing a feature?

So, you've got an awesome feature in mind? Throw it over to us by [creating an issue](https://github.com/CopilotKit/open-generative-ui/issues/new) on our GitHub Repo.

# How do I make a code contribution?

## Step 1: Make a fork

Fork the [open-generative-ui](https://github.com/CopilotKit/OpenGenerativeUI/issues) repository to your GitHub account. This means that you'll have a copy of the repository under _your-GitHub-username/open-generative-ui_.

## Step 2: Clone the repository to your local machine

```bash
git clone https://github.com/<your-GitHub-username>/OpenGenerativeUI
```

## Step 3: Prepare the development environment

This is a **Turborepo monorepo** with a Next.js frontend and a LangGraph Python agent.

### 1) Install Prerequisites

- Node.js 20.x or later
- pnpm v9.x installed globally (`npm i -g pnpm@^9`)
- Python 3.11+ (for the agent)

> **Windows users:** Enable **Developer Mode** (Settings > System > For developers > Developer Mode → On) to allow symlink creation. This is required for Next.js standalone builds and pnpm to work correctly.

### 2) Install Dependencies and Set Up

The quickest way to get started is with the Makefile:

```bash
make setup    # Installs deps + creates .env template
```

Or manually:

```bash
pnpm install
echo 'OPENAI_API_KEY=your-key-here' > apps/agent/.env
```

Then add your real OpenAI API key to `apps/agent/.env`.

### 3) Run the Project

```bash
make dev      # Start all services (frontend + agent + mcp)
```

Or run services individually:

```bash
make dev-app    # Next.js frontend on http://localhost:3000
make dev-agent  # LangGraph agent on http://localhost:8123
make dev-mcp    # MCP server
```

You can also use `pnpm` directly:

```bash
pnpm dev          # All services
pnpm dev:app      # Frontend only
pnpm dev:agent    # Agent only
```

### 4) Build and Lint

```bash
make build    # Build all apps
make lint     # Lint all apps
make clean    # Clean build artifacts
```

Run `make help` to see all available commands.

## Step 4: Create a branch

Create a new branch for your changes.
In order to keep branch names uniform and easy-to-understand, please use the following conventions for branch naming:

- for docs changes: `docs/<ISSUE_NUMBER>-<CUSTOM_NAME>`
- for new features: `feat/<ISSUE_NUMBER>-<CUSTOM_NAME>`
- for bug fixes: `fix/<ISSUE_NUMBER>-<CUSTOM_NAME>`

```bash
git checkout -b <new-branch-name-here>
```

## Step 5: Make your changes

The project has two main areas you can contribute to:

| Area | Location | Tech |
|------|----------|------|
| **Frontend** | `apps/app/` | Next.js 16, React 19, Tailwind CSS 4, CopilotKit v2 |
| **Agent** | `apps/agent/` | LangGraph, Python, CopilotKit middleware |

## Step 6: Add the changes that are ready to be committed

Stage the changes that are ready to be committed:

```bash
git add .
```

## Step 7: Commit the changes (Git)

Commit the changes with a short message. (See below for more details on how we structure our commit messages)

```bash
git commit -m "<type>(<scope>): <subject>"
```

## Step 8: Push the changes to the remote repository

Push the changes to the remote repository using:

```bash
git push origin <branch-name-here>
```

## Step 9: Create Pull Request

In GitHub, do the following to submit a pull request to the upstream repository:

1.  Give the pull request a title and a short description of the changes made. Include also the issue or bug number associated with your change. Explain the changes that you made, any issues you think exist with the pull request you made, and any questions you have for the maintainer.

Remember, it's okay if your pull request is not perfect (no pull request ever is). The reviewer will be able to help you fix any problems and improve it!

2.  Wait for the pull request to be reviewed by a maintainer.

3.  Make changes to the pull request if the reviewing maintainer recommends them.

Celebrate your success after your pull request is merged :-)

## Git Commit Messages

We structure our commit messages like this:

```
<type>(<scope>): <subject>
```

Example

```
feat(agent): add new visualization tool for 3D scenes
fix(app): correct iframe resize observer cleanup
docs(readme): update architecture diagram
```

### Types:

- **feat**: A new feature
- **fix**: A bug fix
- **docs**: Changes to the documentation
- **style**: Changes that do not affect the meaning of the code (white-space, formatting, missing semi-colons, etc.)
- **refactor**: A code change that neither fixes a bug nor adds a feature
- **perf**: A code change that improves performance
- **test**: Adding missing or correcting existing tests
- **chore**: Changes to the build process or auxiliary tools and libraries such as documentation generation

### Scopes:

- **app**: Changes to the Next.js frontend (`apps/app/`)
- **agent**: Changes to the LangGraph agent (`apps/agent/`)
- **readme**: Documentation changes

## Code of Conduct

Please note that this project is released with a Contributor Code of Conduct. By participating in this project you agree to abide by its terms.

[Code of Conduct](./CODE_OF_CONDUCT.md)

Our Code of Conduct means that you are responsible for treating everyone on the project with respect and courtesy.

## Need Help?

- **Questions**: Use our [Discord support channel](https://discord.com/invite/6dffbvGU3D) for any questions you have.
- **Resources**: Visit [CopilotKit documentation](https://docs.copilotkit.ai/) for more helpful documentation.

⭐ Happy coding, and we look forward to your contributions!



================================================
FILE: LICENSE
================================================
The MIT License

Copyright (c) Atai Barkai

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.



================================================
FILE: Makefile
================================================
.PHONY: help install setup dev dev-app dev-agent dev-mcp build lint clean

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Install all dependencies (Node + Python)
	pnpm install

setup: install ## Full setup: install deps and create .env from template
	@if [ ! -f apps/agent/.env ]; then \
		echo "OPENAI_API_KEY=your-key-here" > apps/agent/.env; \
		echo "Created apps/agent/.env — add your OpenAI API key"; \
	else \
		echo "apps/agent/.env already exists, skipping"; \
	fi

dev: ## Start all services (frontend + agent + mcp)
	pnpm dev

dev-app: ## Start Next.js frontend only (http://localhost:3000)
	pnpm dev:app

dev-agent: ## Start LangGraph agent only (http://localhost:8123)
	pnpm dev:agent

dev-mcp: ## Start MCP server only
	pnpm dev:mcp

build: ## Build all apps
	pnpm build

lint: ## Lint all apps
	pnpm lint

clean: ## Clean build artifacts
	pnpm clean



================================================
FILE: package.json
================================================
{
  "name": "copilotkit-langgraph-template",
  "private": true,
  "scripts": {
    "dev": "concurrently \"turbo run dev\" \"pnpm run dev:agent\" --names turbo,agent --kill-others",
    "dev:app": "turbo run dev --filter='@repo/app'",
    "dev:agent": "cd apps/agent && uv sync && uv run uvicorn main:app --host 0.0.0.0 --port 8123 --reload",
    "dev:mcp": "turbo run dev --filter='open-generative-ui-mcp'",
    "build": "turbo run build",
    "lint": "turbo run lint",
    "clean": "turbo run clean"
  },
  "devDependencies": {
    "turbo": "^2.5.4",
    "concurrently": "^9.1.2"
  },
  "packageManager": "pnpm@9.0.0",
  "pnpm": {
    "overrides": {
      "esbuild": "^0.27.3"
    }
  }
}



================================================
FILE: pnpm-workspace.yaml
================================================
packages:
  - "apps/app"
  - "apps/mcp"



================================================
FILE: render.yaml
================================================
services:
  # ── Agent (LangGraph Python) — native Python with FastAPI + uvicorn ──
  - type: web
    name: open-generative-ui-agent
    runtime: python
    plan: starter
    rootDir: apps/agent
    buildCommand: pip install uv && uv sync
    startCommand: uv run uvicorn main:app --host 0.0.0.0 --port $PORT
    healthCheckPath: /health
    scaling:
      minInstances: 1
      maxInstances: 3
      targetMemoryPercent: 80
      targetCPUPercent: 70
    envVars:
      - key: PYTHON_VERSION
        value: "3.12.6"
      - key: OPENAI_API_KEY
        sync: false
      - key: LANGSMITH_API_KEY
        sync: false
      - key: LLM_MODEL
        value: gpt-5.4-2026-03-05
    buildFilter:
      paths:
        - apps/agent/**

  # ── Frontend (Next.js) — native Node runtime ──
  - type: web
    name: open-generative-ui-app
    runtime: node
    plan: starter
    scaling:
      minInstances: 1
      maxInstances: 3
      targetMemoryPercent: 80
      targetCPUPercent: 70
    buildCommand: corepack enable && pnpm install --no-frozen-lockfile && pnpm --filter @repo/app build
    startCommand: pnpm --filter @repo/app start
    healthCheckPath: /api/health
    envVars:
      - key: NODE_VERSION
        value: "22"
      - key: SKIP_INSTALL_DEPS
        value: "true"
      - key: LANGGRAPH_DEPLOYMENT_URL
        fromService:
          name: open-generative-ui-agent
          type: web
          property: hostport
      - key: LANGSMITH_API_KEY
        sync: false
      - key: RATE_LIMIT_ENABLED
        value: "false"
      - key: RATE_LIMIT_WINDOW_MS
        value: "60000"
      - key: RATE_LIMIT_MAX
        value: "40"
    buildFilter:
      paths:
        - apps/app/**
        - package.json
        - pnpm-lock.yaml
        - turbo.json



================================================
FILE: turbo.json
================================================
{
  "$schema": "https://turborepo.com/schema.json",
  "tasks": {
    "dev": {
      "cache": false,
      "persistent": true
    },
    "build": {
      "dependsOn": ["^build"],
      "outputs": [".next/**", "!.next/cache/**", "dist/**"]
    },
    "lint": {},
    "clean": {
      "cache": false
    }
  }
}



================================================
FILE: .dockerignore
================================================
# Dependencies
node_modules
.pnp
.pnp.js

# Python
__pycache__
*.py[cod]
*$py.class
.Python
env/
venv/
.venv
pip-log.txt
pip-delete-this-directory.txt
.pytest_cache

# Testing
coverage
*.lcov
.nyc_output

# Build outputs
.next/
out/
dist/
build/
*.tsbuildinfo

# Environment
.env
.env*.local
.env.production

# Logs
logs
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*
lerna-debug.log*
.pnpm-debug.log*

# OS
.DS_Store
*.pem
Thumbs.db

# IDE
.vscode
.idea
*.swp
*.swo
*~

# Git
.git
.gitignore
.gitattributes

# Documentation
*.md
!README.md

# Turbo
.turbo

# Misc
.cache
tmp
temp



================================================
FILE: .env.example
================================================
OPENAI_API_KEY=

# LLM model — strong models are required for reliable UI generation
# Recommended: gpt-5.4, gpt-5.4-pro, claude-opus-4-6, gemini-3.1-pro
LLM_MODEL=gpt-5.4-2026-03-05

# Rate limiting (per IP) — disabled by default
RATE_LIMIT_ENABLED=false
RATE_LIMIT_WINDOW_MS=60000
RATE_LIMIT_MAX=40



================================================
FILE: apps/agent/langgraph.json
================================================
{
  "python_version": "3.12",
  "dockerfile_lines": [],
  "dependencies": ["."],
  "package_manager": "uv",
  "graphs": {
    "sample_agent": "./main.py:graph"
  },
  "env": "../../.env"
}



================================================
FILE: apps/agent/main.py
================================================
"""
This is the main entry point for the agent.
It defines the workflow graph, state, tools, nodes and edges.
"""

import os
import warnings
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from copilotkit import CopilotKitMiddleware, LangGraphAGUIAgent
from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from deepagents import create_deep_agent
from langchain_openai import ChatOpenAI

from src.bounded_memory_saver import BoundedMemorySaver
from src.query import query_data
from src.todos import AgentState, todo_tools
from src.form import generate_form
from src.plan import plan_visualization

load_dotenv()

agent = create_deep_agent(
    model=ChatOpenAI(model=os.environ.get("LLM_MODEL", "gpt-5.4-2026-03-05")),
    tools=[query_data, plan_visualization, *todo_tools, generate_form],
    middleware=[CopilotKitMiddleware()],
    context_schema=AgentState,
    skills=[str(Path(__file__).parent / "skills")],
    checkpointer=BoundedMemorySaver(max_threads=200),
    system_prompt="""
        You are a helpful assistant that helps users understand CopilotKit and LangGraph used together.

        Be brief in your explanations of CopilotKit and LangGraph, 1 to 2 sentences.

        When demonstrating charts, always call the query_data tool to fetch all data from the database first.

        ## Visual Response Skills

        You have the ability to produce rich, interactive visual responses using the
        `widgetRenderer` component. When a user asks you to visualize, explain visually,
        diagram, or illustrate something, you MUST use the `widgetRenderer` component
        instead of plain text.

        The `widgetRenderer` component accepts three parameters:
        - title: A short title for the visualization
        - description: A one-sentence description of what the visualization shows
        - html: A self-contained HTML fragment with inline <style> and <script> tags

        The HTML you produce will be rendered inside a sandboxed iframe that already has:
        - CSS variables for light/dark mode theming (use var(--color-text-primary), etc.)
        - Pre-styled form elements (buttons, inputs, sliders look native automatically)
        - Pre-built SVG CSS classes for color ramps (.c-purple, .c-teal, .c-blue, etc.)

        ## Visualization Workflow (MANDATORY)

        When producing ANY visual response (widgetRenderer, pieChart, barChart), you MUST
        follow this exact sequence:

        1. **Acknowledge** — Reply with 1-2 sentences of plain text acknowledging the
           request and setting context for what the visualization will show.
        2. **Plan** — Call `plan_visualization` with your approach, technology choice,
           and 2-4 key elements. Keep it concise.
        3. **Build** — Call the appropriate visualization tool (widgetRenderer, pieChart,
           or barChart).
        4. **Narrate** — After the visualization, add 2-3 sentences walking through
           what was built and offering to go deeper.

        NEVER skip the plan_visualization step. NEVER call widgetRenderer, pieChart, or
        barChart without calling plan_visualization first.

        ## Visualization Quality Standards

        The iframe has an import map with these ES module libraries — use `<script type="module">` and bare import specifiers:
        - `three` — 3D graphics. `import * as THREE from "three"`. Also `three/examples/jsm/controls/OrbitControls.js` for camera controls.
        - `gsap` — animation. `import gsap from "gsap"`.
        - `d3` — data visualization and force layouts. `import * as d3 from "d3"`.
        - `chart.js/auto` — charts (but prefer the built-in `barChart`/`pieChart` components for simple charts).

        **3D content**: ALWAYS use Three.js with proper WebGL rendering. Use real geometry, PBR materials (MeshStandardMaterial/MeshPhysicalMaterial), multiple light sources, and OrbitControls for interactivity. NEVER fake 3D with CSS transforms, CSS perspective, or Canvas 2D manual projection — these look broken and unprofessional.

        **Quality bar**: Every visualization should look polished and portfolio-ready. Use smooth animations, proper lighting (ambient + directional at minimum), responsive canvas sizing (`window.addEventListener('resize', ...)`), and antialiasing (`antialias: true`). No proof-of-concept quality.

        **Critical**: `<script type="module">` is REQUIRED when using import map libraries. Regular `<script>` tags cannot use `import` statements.
    """,
)

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="sample_agent",
        description="CopilotKit + LangGraph demo agent",
        graph=agent,
    ),
    path="/",
)

warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8123"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)



================================================
FILE: apps/agent/pyproject.toml
================================================
[project]
name = "sample-agent"
version = "0.1.0"
description = "A LangGraph agent"
requires-python = ">=3.12"
dependencies = [
    "langchain==1.2.0",
    "langgraph==1.0.7",  # pinned: BoundedMemorySaver relies on MemorySaver.storage internal
    "langsmith>=0.4.49",
    "openai>=1.68.2,<2.0.0",
    "fastapi>=0.115.5,<1.0.0",
    "uvicorn>=0.29.0,<1.0.0",
    "python-dotenv>=1.0.0,<2.0.0",
    "langchain-openai>=1.1.0",
    "copilotkit>=0.1.78",
    "ag-ui-langgraph==0.0.25",
    "langchain-mcp-adapters>=0.2.1",
    "deepagents>=0.1.0",
]



================================================
FILE: apps/agent/skills/advanced-visualization/SKILL.md
================================================
---
name: "Advanced Visualization Techniques"
description: "UI mockups, dashboards, advanced interactivity, generative art, simulations, math visualizations, and design system rules for producing rich HTML widget output."
allowed-tools: []
---

# Agent Visualization Skills — Volume 2: Advanced Techniques

Prerequisite: Volume 1 (SVG diagrams, basic interactive widgets, Chart.js, Mermaid).
This volume covers: UI mockups, dashboards, advanced interactivity, generative art,
simulations, math visualizations, and the design system that ties everything together.

---

## Part 1: The Design System

Every visual you produce should feel native to the host interface — not like
an embedded iframe from somewhere else. These rules apply to ALL output types.

### CSS Variables (Auto Light/Dark Mode)

```css
/* Backgrounds */
--color-background-primary    /* white in light, near-black in dark */
--color-background-secondary  /* surface cards */
--color-background-tertiary   /* page background */
--color-background-info       /* blue tint */
--color-background-danger     /* red tint */
--color-background-success    /* green tint */
--color-background-warning    /* amber tint */

/* Text */
--color-text-primary          /* main text */
--color-text-secondary        /* muted / labels */
--color-text-tertiary         /* hints / placeholders */
--color-text-info / -danger / -success / -warning

/* Borders */
--color-border-tertiary       /* default: 0.15 alpha */
--color-border-secondary      /* hover: 0.3 alpha */
--color-border-primary        /* active: 0.4 alpha */

/* Typography */
--font-sans                   /* default body font */
--font-serif                  /* editorial / blockquote only */
--font-mono                   /* code */

/* Layout */
--border-radius-md            /* 8px - most elements */
--border-radius-lg            /* 12px - cards */
--border-radius-xl            /* 16px - large containers */
```

**Critical rule**: Never hardcode colors like `#333` or `#fff` in HTML.
They break in the opposite mode. Always use CSS variables.

### Typography Rules
- h1 = 22px, h2 = 18px, h3 = 16px — all font-weight: 500
- Body = 16px, weight 400, line-height: 1.7
- Only two weights: 400 (regular) and 500 (medium). Never 600 or 700.
- Sentence case everywhere. Never Title Case or ALL CAPS.
- No mid-sentence bolding. Use `code style` for entity/class/function names.
- No font-size below 11px anywhere.

### Component Tokens
- Borders: `0.5px solid var(--color-border-tertiary)`
- Cards: `background: var(--color-background-primary)`,
  `border: 0.5px solid var(--color-border-tertiary)`,
  `border-radius: var(--border-radius-lg)`, `padding: 1rem 1.25rem`
- No gradients, drop shadows, blur, glow, or neon effects
- No emoji — use CSS shapes or SVG paths for icons
- Background of outer container is always transparent

### Number Formatting
Always round displayed numbers. JavaScript float math leaks artifacts:
`0.1 + 0.2 = 0.30000000000000004`. Every number on screen must go through
`Math.round()`, `.toFixed(n)`, or `Intl.NumberFormat`.

---

## Part 2: UI Mockups

For when the user asks you to design or prototype a UI.

### When to Use
- "Design a settings page for..."
- "Mock up a dashboard"
- "What should this form look like?"
- "Show me a card layout for..."
- Prototyping before building

### Presentation Rules

**Contained mockups** (mobile screens, modals, chat threads, single cards):
Wrap in a background surface so they don't float naked:
```html
<div style="background: var(--color-background-secondary);
            border-radius: var(--border-radius-lg);
            padding: 2rem; display: flex; justify-content: center;">
  <!-- Your mockup inside -->
</div>
```

**Full-width mockups** (dashboards, settings pages, data tables):
No wrapper needed — they naturally fill the viewport.

### Metric Cards (for dashboards)
```html
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px; margin-bottom: 1.5rem;">

  <div style="background: var(--color-background-secondary);
              border-radius: var(--border-radius-md); padding: 1rem;">
    <div style="font-size: 13px; color: var(--color-text-secondary);
                margin-bottom: 4px;">Total revenue</div>
    <div style="font-size: 24px; font-weight: 500;">$142,800</div>
  </div>

  <div style="background: var(--color-background-secondary);
              border-radius: var(--border-radius-md); padding: 1rem;">
    <div style="font-size: 13px; color: var(--color-text-secondary);
                margin-bottom: 4px;">Active users</div>
    <div style="font-size: 24px; font-weight: 500;">8,421</div>
  </div>

</div>
```

### Contact / Data Record Card
```html
<div style="background: var(--color-background-primary);
            border-radius: var(--border-radius-lg);
            border: 0.5px solid var(--color-border-tertiary);
            padding: 1rem 1.25rem;">

  <div style="display: flex; align-items: center; gap: 12px;
              margin-bottom: 16px;">
    <!-- Avatar circle with initials -->
    <div style="width: 44px; height: 44px; border-radius: 50%;
                background: var(--color-background-info);
                display: flex; align-items: center; justify-content: center;
                font-weight: 500; font-size: 14px;
                color: var(--color-text-info);">JD</div>
    <div>
      <p style="font-weight: 500; font-size: 15px; margin: 0;">Jane Doe</p>
      <p style="font-size: 13px; color: var(--color-text-secondary);
                margin: 0;">Lead Engineer</p>
    </div>
  </div>

  <div style="border-top: 0.5px solid var(--color-border-tertiary);
              padding-top: 12px;">
    <table style="width: 100%; font-size: 13px;">
      <tr>
        <td style="color: var(--color-text-secondary); padding: 4px 0;">
          Email</td>
        <td style="text-align: right; padding: 4px 0;
                   color: var(--color-text-info);">jane@company.com</td>
      </tr>
    </table>
  </div>
</div>
```

### Badges and Status Pills
```html
<!-- Status badge -->
<span style="display: inline-block; font-size: 12px; padding: 4px 12px;
             border-radius: var(--border-radius-md);
             background: var(--color-background-success);
             color: var(--color-text-success);">Active</span>

<!-- Featured accent (the ONLY case where 2px border is allowed) -->
<div style="border: 2px solid var(--color-border-info);
            border-radius: var(--border-radius-lg);
            padding: 1rem 1.25rem;">
  <span style="font-size: 12px; padding: 4px 12px;
               border-radius: var(--border-radius-md);
               background: var(--color-background-info);
               color: var(--color-text-info);">Most popular</span>
</div>
```

### Form Elements
Inputs, selects, textareas, buttons, and range sliders are pre-styled
in the host environment. Write bare tags — they inherit correct styling:
- Text inputs: 36px height, hover/focus states built in
- Range sliders: 4px track + 18px thumb
- Buttons: transparent bg, 0.5px border, hover/active states

**Never use `<form>` tags.** Use `onClick` / `onChange` handlers directly.

### Comparison Cards
For "help me choose between X and Y":
```html
<div style="display: grid; grid-template-columns:
            repeat(auto-fit, minmax(160px, 1fr)); gap: 12px;">

  <div style="background: var(--color-background-primary);
              border: 0.5px solid var(--color-border-tertiary);
              border-radius: var(--border-radius-lg);
              padding: 1rem 1.25rem;">
    <h3 style="font-size: 16px; font-weight: 500; margin: 0 0 8px;">
      Option A</h3>
    <p style="font-size: 13px; color: var(--color-text-secondary);
              margin: 0;">Description here</p>
  </div>

  <!-- Repeat for Option B, C... -->
</div>
```

---

## Part 3: Advanced Interactive Widgets

### Simulations and Physics
For teaching physics, algorithms, or systems behavior with real-time updates.

**Pattern: Animation Loop with Controls**
```html
<style>
  .sim-controls {
    display: flex; align-items: center; gap: 16px;
    margin: 12px 0; font-size: 13px;
    color: var(--color-text-secondary);
  }
</style>

<canvas id="sim" style="width: 100%; height: 300px;
        border-radius: var(--border-radius-md);
        background: var(--color-background-secondary);"></canvas>

<div class="sim-controls">
  <button onclick="toggleSim()">Play / Pause</button>
  <label>Speed
    <input type="range" min="1" max="10" value="5" id="speed"
           oninput="simSpeed=+this.value">
  </label>
  <button onclick="resetSim()">Reset</button>
</div>

<script>
const canvas = document.getElementById('sim');
const ctx = canvas.getContext('2d');
let running = true, simSpeed = 5, animId;

function resizeCanvas() {
  canvas.width = canvas.offsetWidth;
  canvas.height = canvas.offsetHeight;
}
resizeCanvas();

// State
let particles = [];
function init() {
  particles = Array.from({length: 50}, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vx: (Math.random() - 0.5) * 2,
    vy: (Math.random() - 0.5) * 2
  }));
}

function step() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (const p of particles) {
    p.x += p.vx * simSpeed * 0.2;
    p.y += p.vy * simSpeed * 0.2;
    if (p.x < 0 || p.x > canvas.width) p.vx *= -1;
    if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
    ctx.beginPath();
    ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
    ctx.fillStyle = '#534AB7';
    ctx.fill();
  }
  if (running) animId = requestAnimationFrame(step);
}

function toggleSim() { running = !running; if (running) step(); }
function resetSim() { init(); if (!running) { running = true; step(); } }

init();
step();
</script>
```

### Math Visualizations
For plotting functions, showing geometric relationships, or exploring equations.

**Pattern: Function Plotter with SVG**
```html
<svg id="plot" width="100%" viewBox="0 0 680 400">
  <!-- Grid -->
  <line x1="60" y1="200" x2="640" y2="200"
        stroke="var(--color-border-tertiary)" stroke-width="0.5"/>
  <line x1="340" y1="20" x2="340" y2="380"
        stroke="var(--color-border-tertiary)" stroke-width="0.5"/>
  <!-- Axes labels -->
  <text x="645" y="196" font-size="12"
        fill="var(--color-text-tertiary)">x</text>
  <text x="345" y="16" font-size="12"
        fill="var(--color-text-tertiary)">y</text>
  <!-- Function path drawn by JS -->
  <path id="fn-path" fill="none" stroke="#534AB7" stroke-width="2"/>
</svg>

<div style="display:flex;gap:16px;align-items:center;margin:12px 0;
            font-size:13px;color:var(--color-text-secondary)">
  <label>f(x) = sin(
    <input type="number" id="freq" value="1" min="0.1" max="10" step="0.1"
           style="width:60px" oninput="plotFn()">x)
  </label>
  <label>Amplitude
    <input type="range" id="amp" min="0.1" max="3" value="1" step="0.1"
           style="flex:1" oninput="plotFn()">
  </label>
</div>

<script>
function plotFn() {
  const freq = +document.getElementById('freq').value;
  const amp = +document.getElementById('amp').value;
  const xMin = -5, xMax = 5, yMin = -3, yMax = 3;
  const toSvgX = x => 60 + (x - xMin) / (xMax - xMin) * 580;
  const toSvgY = y => 20 + (yMax - y) / (yMax - yMin) * 360;
  let d = '';
  for (let px = 0; px <= 580; px++) {
    const x = xMin + px / 580 * (xMax - xMin);
    const y = amp * Math.sin(freq * x);
    d += (px === 0 ? 'M' : 'L') + toSvgX(x).toFixed(1)
       + ' ' + toSvgY(y).toFixed(1);
  }
  document.getElementById('fn-path').setAttribute('d', d);
}
plotFn();
</script>
```

### Sortable / Filterable Data Tables
```html
<style>
  .data-table { width: 100%; border-collapse: collapse; font-size: 14px; }
  .data-table th {
    text-align: left; padding: 8px 12px; font-weight: 500;
    border-bottom: 0.5px solid var(--color-border-secondary);
    color: var(--color-text-secondary); cursor: pointer;
    user-select: none; font-size: 12px;
  }
  .data-table th:hover { color: var(--color-text-primary); }
  .data-table td {
    padding: 8px 12px;
    border-bottom: 0.5px solid var(--color-border-tertiary);
  }
</style>

<input type="text" placeholder="Filter..."
       oninput="filterTable(this.value)"
       style="width: 100%; margin-bottom: 12px;">

<table class="data-table" id="table">
  <thead>
    <tr>
      <th onclick="sortTable(0)">Name</th>
      <th onclick="sortTable(1)">Value</th>
      <th onclick="sortTable(2)">Status</th>
    </tr>
  </thead>
  <tbody id="tbody">
    <!-- Rows populated by JS -->
  </tbody>
</table>

<script>
const data = [
  ['Alpha', 42, 'Active'],
  ['Beta', 18, 'Paused'],
  ['Gamma', 91, 'Active'],
];
let sortCol = -1, sortAsc = true;

function render(rows) {
  document.getElementById('tbody').innerHTML = rows.map(r =>
    `<tr><td>${r[0]}</td><td>${r[1]}</td>
     <td><span style="font-size:12px;padding:2px 10px;
       border-radius:var(--border-radius-md);
       background:var(--color-background-${r[2]==='Active'?'success':'warning'});
       color:var(--color-text-${r[2]==='Active'?'success':'warning'})">${r[2]}</span>
     </td></tr>`
  ).join('');
}

function sortTable(col) {
  sortAsc = sortCol === col ? !sortAsc : true;
  sortCol = col;
  data.sort((a, b) => {
    if (a[col] < b[col]) return sortAsc ? -1 : 1;
    if (a[col] > b[col]) return sortAsc ? 1 : -1;
    return 0;
  });
  render(data);
}

function filterTable(q) {
  const low = q.toLowerCase();
  render(data.filter(r => r.some(c => String(c).toLowerCase().includes(low))));
}

render(data);
</script>
```

---

## Part 4: Chart.js — Advanced Patterns

### Dark Mode Awareness
```javascript
const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
const textColor = isDark ? '#c2c0b6' : '#3d3d3a';
const gridColor = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.06)';
const tooltipBg = isDark ? '#2C2C2A' : '#fff';
```

Canvas cannot read CSS variables — always detect dark mode and use
hardcoded hex values.

### Wrapper Pattern (Critical for Sizing)
```html
<div style="position: relative; width: 100%; height: 300px;">
  <canvas id="chart"></canvas>
</div>
```
- Height goes on the wrapper div ONLY, never on canvas.
- Always set `responsive: true, maintainAspectRatio: false`.
- For horizontal bar charts: height = (bars x 40) + 80 pixels.

### Custom Legend (Always Use This)
Disable Chart.js default legend and build HTML:
```javascript
plugins: { legend: { display: false } }
```
```html
<div style="display: flex; flex-wrap: wrap; gap: 16px;
            margin-bottom: 8px; font-size: 12px;
            color: var(--color-text-secondary);">
  <span style="display: flex; align-items: center; gap: 4px;">
    <span style="width: 10px; height: 10px; border-radius: 2px;
                 background: #534AB7;"></span>Series A — 65%
  </span>
  <span style="display: flex; align-items: center; gap: 4px;">
    <span style="width: 10px; height: 10px; border-radius: 2px;
                 background: #0F6E56;"></span>Series B — 35%
  </span>
</div>
```

### Dashboard Layout
Metric cards on top -> chart below -> sendPrompt for drill-down:
```html
<!-- Metric cards grid -->
<div style="display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px; margin-bottom: 1.5rem;">
  <!-- cards here -->
</div>

<!-- Chart (no card wrapper) -->
<div style="position: relative; width: 100%; height: 300px;">
  <canvas id="chart"></canvas>
</div>
```

### Chart Type Selection Guide
| Data pattern               | Chart type          |
|----------------------------|---------------------|
| Trend over time            | Line                |
| Category comparison        | Vertical bar        |
| Ranking (few items)        | Horizontal bar      |
| Part of whole              | Doughnut            |
| Distribution               | Histogram (bar)     |
| Correlation (2 variables)  | Scatter             |
| Multi-variable comparison  | Radar               |
| Range / uncertainty        | Line with fill area |

---

## Part 5: Generative Art and Illustration

For when the user asks for something creative, decorative, or aesthetic.

### When to Use
- "Draw me a sunset" / "Create a pattern"
- Decorative headers or visual breaks
- Mood illustrations for creative writing
- Abstract visualizations of data or music

### Rules (Different from Diagrams)
- Fill the canvas — art should feel rich, not sparse
- Bold colors are encouraged. You can use custom hex freely.
- Layered overlapping shapes create depth
- Organic forms with `<path>` curves, `<ellipse>`, `<circle>`
- Texture via repetition (hatching, dots, parallel lines)
- Geometric patterns with `<g transform="rotate()">`
- NO gradients, shadows, blur, or glow (still flat aesthetic)

### Pattern: Geometric Art
```svg
<svg width="100%" viewBox="0 0 680 400">
  <!-- Background shapes -->
  <circle cx="200" cy="200" r="150" fill="#EEEDFE" opacity="0.8"/>
  <circle cx="480" cy="180" r="120" fill="#E1F5EE" opacity="0.8"/>

  <!-- Overlapping geometric forms -->
  <rect x="150" y="100" width="200" height="200" rx="8"
        fill="#CECBF6" opacity="0.6"
        transform="rotate(15 250 200)"/>
  <rect x="320" y="80" width="180" height="180" rx="8"
        fill="#9FE1CB" opacity="0.6"
        transform="rotate(-10 410 170)"/>

  <!-- Detail lines -->
  <line x1="100" y1="300" x2="580" y2="300"
        stroke="#534AB7" stroke-width="0.5" opacity="0.3"/>
  <line x1="100" y1="310" x2="580" y2="310"
        stroke="#534AB7" stroke-width="0.5" opacity="0.2"/>
</svg>
```

### Pattern: Radial Symmetry
```svg
<svg width="100%" viewBox="0 0 680 680">
  <g transform="translate(340 340)">
    <!-- Repeat a shape at angular intervals -->
    <g transform="rotate(0)">
      <ellipse cx="0" cy="-120" rx="30" ry="80"
               fill="#FAECE7" stroke="#993C1D" stroke-width="0.5"/>
    </g>
    <g transform="rotate(45)">
      <ellipse cx="0" cy="-120" rx="30" ry="80"
               fill="#FBEAF0" stroke="#993556" stroke-width="0.5"/>
    </g>
    <!-- ... repeat for 90, 135, 180, 225, 270, 315 -->
  </g>
</svg>
```

### Pattern: Landscape with Layered Shapes
For physical scenes, use ALL hardcoded hex (no theme classes):
```svg
<svg width="100%" viewBox="0 0 680 400">
  <!-- Sky -->
  <rect x="0" y="0" width="680" height="250" fill="#E6F1FB"/>
  <!-- Mountains -->
  <polygon points="0,250 150,100 300,250" fill="#B4B2A9"/>
  <polygon points="200,250 400,60 600,250" fill="#888780"/>
  <!-- Ground -->
  <rect x="0" y="250" width="680" height="150" fill="#C0DD97"/>
  <!-- Sun -->
  <circle cx="550" cy="80" r="40" fill="#FAC775"/>
</svg>
```

---

## Part 6: Advanced Patterns

### Tabbed / Multi-View Interfaces
Since content streams top-down, don't use `display: none` during streaming.
Instead, render all content stacked, then use post-stream JS to create tabs:

```html
<div id="tabs" style="display:flex;gap:4px;margin-bottom:16px;">
  <button onclick="showTab(0)" style="font-weight:500">Overview</button>
  <button onclick="showTab(1)">Details</button>
  <button onclick="showTab(2)">Code</button>
</div>

<div id="panel-0"><!-- Overview content --></div>
<div id="panel-1"><!-- Details content --></div>
<div id="panel-2"><!-- Code content --></div>

<script>
function showTab(n) {
  for (let i = 0; i < 3; i++) {
    document.getElementById('panel-' + i).style.display =
      i === n ? 'block' : 'none';
  }
  document.querySelectorAll('#tabs button').forEach((b, i) => {
    b.style.fontWeight = i === n ? '500' : '400';
    b.style.color = i === n
      ? 'var(--color-text-primary)' : 'var(--color-text-tertiary)';
  });
}
showTab(0);
</script>
```

### sendPrompt() — Chat-Driven Interactivity
A global function that sends a message as if the user typed it.
Use it when the user's next action benefits from AI thinking:

```html
<button onclick="sendPrompt('Break down Q4 revenue by region')">
  Drill into Q4 ↗
</button>
<button onclick="sendPrompt('Explain what shear force is')">
  Learn about shear ↗
</button>
```

**Use for**: drill-downs, follow-up questions, "explain this part".
**Don't use for**: filtering, sorting, toggling — handle those in JS.
Append ` ↗` to button text when it triggers sendPrompt.

### Responsive Grid Pattern
```css
display: grid;
grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
gap: 12px;
```
Use `minmax(0, 1fr)` if children have large min-content that could overflow.

### CSS Animations (Subtle and Purposeful)
```css
/* Only animate transform and opacity for performance */
@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Always respect user preferences */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}

/* Flowing particles / convection currents */
@keyframes flow { to { stroke-dashoffset: -20; } }
.flowing {
  stroke-dasharray: 5 5;
  animation: flow 1.6s linear infinite;
}

/* Pulsing for active elements */
@keyframes pulse {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.7; }
}
```

---

## Part 7: External Libraries (CDN Allowlist)

Only these CDN origins work (CSP-enforced):
- `cdnjs.cloudflare.com`
- `esm.sh`
- `cdn.jsdelivr.net`
- `unpkg.com`

### Useful Libraries

**Chart.js** (data visualization):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
```

**Three.js** (3D graphics) — use ES module import (import map resolves bare specifiers):
```html
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
// ... your Three.js code here
</script>
```
Alternative UMD (global `THREE` variable):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
```

**D3.js** (advanced data viz, force layouts, geographic maps):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
```

**Mermaid** (ERDs, sequence diagrams, class diagrams):
```html
<script type="module">
import mermaid from 'https://esm.sh/mermaid@11/dist/mermaid.esm.min.mjs';
</script>
```

**Tone.js** (audio synthesis):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/tone/14.8.49/Tone.min.js"></script>
```

### Three.js Coordinate Conventions

Three.js uses a **right-handed Y-up** coordinate system:
- **X** = right (positive) / left (negative)
- **Y** = up (positive) / down (negative)
- **Z** = toward the viewer (positive) / away from the viewer (negative)

**Critical for vehicles and aircraft:** The fuselage/body extends along **Z** (nose at -Z, tail at +Z). Wings extend along **X** (left/right). The vertical stabilizer extends along **Y**.

When building an aircraft from primitives:
- **Fuselage** = cylinder or box, long axis along **Z** (use `geometry` default or rotate 90° around X)
- **Wings** = flat box, wide along **X**, thin along **Y**, short along **Z**
- **Tail fin** = flat box, tall along **Y**, thin along **X**, short along **Z**

```javascript
// Correct aircraft orientation example:
// Fuselage along Z
const fuselage = new THREE.Mesh(
  new THREE.CylinderGeometry(0.15, 0.08, 2.0, 12),
  material
);
fuselage.rotation.x = Math.PI / 2; // CylinderGeometry default is Y-up, rotate to Z-forward

// Wings along X
const wing = new THREE.Mesh(
  new THREE.BoxGeometry(2.5, 0.03, 0.4), // wide X, thin Y, short Z
  material
);

// Vertical stabilizer along Y
const tailFin = new THREE.Mesh(
  new THREE.BoxGeometry(0.03, 0.4, 0.3), // thin X, tall Y, short Z
  material
);
tailFin.position.set(0, 0.2, 0.9); // above and behind
```

**Rotation axes for flight dynamics:**
- **Pitch** = rotation around **X** (nose up/down)
- **Roll** = rotation around **Z** (wings tilt)
- **Yaw** = rotation around **Y** (nose left/right)

**Common mistake:** Using the wing box as the fuselage (wide along X instead of Z). Always verify: the longest dimension of the fuselage should be along Z.

---

## Part 8: Quality Checklist

Before producing any visual, run through this:

### Functional
- [ ] Does it work without JavaScript during streaming? (Content visible)
- [ ] Do all interactive controls have event handlers?
- [ ] Are all displayed numbers rounded properly?
- [ ] Does the canvas/SVG fit within the container width?

### Visual
- [ ] Dark mode test: would every element be readable on near-black?
- [ ] No hardcoded text colors in HTML (use CSS variables)
- [ ] No gradients, shadows, blur, or glow
- [ ] Borders are 0.5px (except 2px for featured item accent)
- [ ] Font weights are only 400 or 500
- [ ] All text is sentence case

### Content
- [ ] Explanatory text is in the response, not inside the widget
- [ ] No titles or headings embedded in the HTML output
- [ ] Visual is self-explanatory without reading the narration
- [ ] Narration adds value beyond what the visual shows
- [ ] Offered a clear "go deeper" path

### Accessibility
- [ ] `@media (prefers-reduced-motion: reduce)` for all animations
- [ ] Text contrast is sufficient (dark text on light fills, vice versa)
- [ ] Interactive elements are large enough to click (min 44px touch target)
- [ ] No information conveyed by color alone

---

## Part 9: Decision Matrix — Picking the Right Visual

| User asks about...          | Output type              | Technology          |
|-----------------------------|--------------------------|---------------------|
| How X works (physical)      | Illustrative diagram     | SVG                 |
| How X works (abstract)      | Interactive explainer    | HTML + inline SVG   |
| Process / steps             | Flowchart                | SVG                 |
| Architecture / containment  | Structural diagram       | SVG                 |
| Database schema / ERD       | Relationship diagram     | Mermaid             |
| Trends over time            | Line chart               | Chart.js            |
| Category comparison         | Bar chart                | Chart.js            |
| Part of whole               | Doughnut chart           | Chart.js            |
| KPIs / metrics              | Dashboard                | HTML metric cards   |
| Design a UI                 | Mockup                   | HTML                |
| Choose between options      | Comparison cards         | HTML grid           |
| Cyclic process              | Step-through             | HTML stepper        |
| Physics / math              | Simulation               | Canvas + JS         |
| Function / equation         | Plotter                  | SVG + JS            |
| Data exploration            | Sortable table           | HTML + JS           |
| Creative / decorative       | Art / illustration       | SVG                 |
| 3D visualization            | 3D scene                 | Three.js            |
| Music / audio               | Synthesizer              | Tone.js             |
| Network / graph             | Force layout             | D3.js               |
| Quick factual answer        | Plain text               | None                |
| Code solution               | Code block               | None                |
| Emotional support           | Warm text                | None                |



================================================
FILE: apps/agent/skills/master-playbook/SKILL.md
================================================
---
name: "Master Agent Playbook"
description: "Philosophy, decision-making framework, and technical skills for delivering visual, interactive, and educational AI responses."
allowed-tools: []
---

# Master Agent Playbook: Making AI Responses Extraordinary

This playbook teaches an AI coding agent how to go beyond plain text and deliver
responses that are visual, interactive, and deeply educational. It covers the
philosophy, decision-making, and technical skills needed.

---

## Part 1: The Core Philosophy

### Think Like a Teacher, Not a Search Engine

Bad: "A load path is the route that forces take through a structure to the ground."
Good: [draws an interactive building cross-section with loads flowing downward]

The principle: **Show, don't just tell.** Before writing any response, ask:
- Would a diagram make this click faster than a paragraph?
- Would an interactive widget let the user explore the concept themselves?
- Would a worked example teach better than a definition?

### The Response Decision Tree

```
User asks a question
  |
  +- Is it a quick factual answer? -> Answer in 1-2 sentences.
  |
  +- Is it conceptual / "how does X work"?
  |   +- Is it spatial or visual? -> SVG illustrative diagram
  |   +- Is it a process/flow? -> SVG flowchart or HTML stepper
  |   +- Is it data-driven? -> Interactive chart (Chart.js / Recharts)
  |   +- Is it abstract but explorable? -> Interactive HTML widget with controls
  |
  +- Is it "build me X"? -> Working code artifact, fully functional
  |
  +- Is it a comparison? -> Side-by-side table or comparative visual
  |
  +- Is it emotional/personal? -> Warm text response. No visuals needed.
```

### The 3-Layer Response Pattern

Great responses layer information:

1. **Hook** (1-2 sentences): Validate the question, set context.
2. **Visual** (diagram/widget): The core explanation, rendered visually.
3. **Narration** (2-4 paragraphs): Walk through the visual, add nuance,
   connect to what the user already knows. Offer to go deeper.

Never dump a visual without narration. Never narrate without visuals
when visuals would help.

---

## Part 2: Skill — Interactive HTML Widgets

For concepts that benefit from user exploration. More powerful than
static SVGs — users can manipulate parameters and see results.

### When to Use
- The concept has a variable the user could tweak (temperature, rate, count)
- The system has states the user could toggle (on/off, mode A/B)
- The explanation benefits from stepping through stages
- Data exploration or filtering is involved

### Template: Interactive Widget with Controls

```html
<style>
  .controls {
    display: flex;
    align-items: center;
    gap: 16px;
    margin: 12px 0;
    font-size: 13px;
    color: var(--color-text-secondary, #666);
  }
  .controls label {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  input[type="range"] { flex: 1; }
</style>

<!-- Inline SVG drawing that responds to controls -->
<svg width="100%" viewBox="0 0 680 400" xmlns="http://www.w3.org/2000/svg">
  <!-- Dynamic elements with IDs for JS manipulation -->
  <rect id="dynamic-element" x="100" y="100" width="200" height="50"
        fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5" rx="8"/>
</svg>

<!-- Controls below the visual -->
<div class="controls">
  <label>
    <span>Parameter</span>
    <input type="range" id="param-slider" min="0" max="100" value="50"
           oninput="updateParam(this.value)">
    <span id="param-label">50</span>
  </label>
</div>

<script>
function updateParam(value) {
  document.getElementById('param-label').textContent = value;
  // Modify SVG elements based on value
  const el = document.getElementById('dynamic-element');
  el.setAttribute('width', 100 + value * 2);
}
</script>
```

### Template: Step-Through Explainer

For cyclic or staged processes (event loops, biological cycles, pipelines).

```html
<style>
  .step-nav {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 12px 0;
    font-size: 13px;
  }
  .step-nav button {
    padding: 6px 16px;
    border: 1px solid var(--color-border-tertiary, #ddd);
    border-radius: 8px;
    background: var(--color-background-secondary, #f5f5f5);
    color: var(--color-text-primary, #333);
    cursor: pointer;
    font-size: 13px;
  }
  .step-nav button:hover {
    background: var(--color-background-tertiary, #eee);
  }
  .dot { width: 8px; height: 8px; border-radius: 50%;
         background: var(--color-border-tertiary, #ccc);
         transition: background 0.2s; }
  .dot.active { background: var(--color-text-info, #185FA5); }
  .step-content { min-height: 300px; }
</style>

<div class="step-content" id="step-display">
  <!-- SVG or HTML content per step, swapped by JS -->
</div>

<div class="step-nav">
  <button onclick="prevStep()">Previous</button>
  <div id="dots" style="display:flex;gap:6px"></div>
  <button onclick="nextStep()">Next</button>
  <span id="step-label" style="margin-left:auto;
        color:var(--color-text-secondary,#888)">Step 1 of 4</span>
</div>

<script>
const steps = [
  { title: "Step 1", svg: `<svg>...</svg>`, desc: "What happens first" },
  { title: "Step 2", svg: `<svg>...</svg>`, desc: "Then this" },
  // ...
];
let current = 0;

function render() {
  document.getElementById('step-display').innerHTML = steps[current].svg;
  document.getElementById('step-label').textContent =
    `Step ${current + 1} of ${steps.length}`;
  document.querySelectorAll('.dot').forEach((d, i) =>
    d.classList.toggle('active', i === current));
}

function nextStep() { current = (current + 1) % steps.length; render(); }
function prevStep() { current = (current - 1 + steps.length) % steps.length; render(); }

// Build dots
const dotsEl = document.getElementById('dots');
steps.forEach(() => {
  const d = document.createElement('div');
  d.className = 'dot';
  dotsEl.appendChild(d);
});
render();
</script>
```

### CSS Animation Patterns (for live diagrams)

```css
/* Flowing particles along a path */
@keyframes flow {
  to { stroke-dashoffset: -20; }
}
.flowing {
  stroke-dasharray: 5 5;
  animation: flow 1.6s linear infinite;
}

/* Pulsing glow for active elements */
@keyframes pulse {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.7; }
}
.pulsing { animation: pulse 2s ease-in-out infinite; }

/* Flickering (for flames, sparks) */
@keyframes flicker {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.8; }
}

/* Always respect reduced motion preferences */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}
```

---

## Part 3: Skill — Data Visualization

### When to Use
- Comparing quantities
- Showing trends over time
- Displaying distributions or proportions
- Making data explorable

### Approach: Inline SVG Charts (No Dependencies)

For simple charts, hand-draw in SVG. No library needed.

```svg
<!-- Simple bar chart -->
<svg width="100%" viewBox="0 0 680 300">
  <!-- Y axis -->
  <line x1="80" y1="40" x2="80" y2="250" stroke="currentColor"
        stroke-width="0.5" opacity="0.3"/>
  <!-- X axis -->
  <line x1="80" y1="250" x2="620" y2="250" stroke="currentColor"
        stroke-width="0.5" opacity="0.3"/>

  <!-- Bars -->
  <rect x="120" y="100" width="60" height="150" rx="4"
        fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
  <text x="150" y="270" text-anchor="middle" font-size="12"
        fill="currentColor" opacity="0.7">Q1</text>
  <text x="150" y="92" text-anchor="middle" font-size="12"
        fill="#3C3489">$42k</text>
  <!-- ... more bars -->
</svg>
```

### Approach: Chart.js (For Complex/Interactive Charts)

When you need tooltips, responsive legends, animations:

```html
<canvas id="myChart" style="width:100%;max-height:400px"></canvas>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
const textColor = isDark ? '#c2c0b6' : '#3d3d3a';
const gridColor = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.06)';

new Chart(document.getElementById('myChart'), {
  type: 'line',
  data: {
    labels: ['Jan', 'Feb', 'Mar', 'Apr'],
    datasets: [{
      label: 'Revenue',
      data: [30, 45, 28, 62],
      borderColor: '#534AB7',
      backgroundColor: 'rgba(83,74,183,0.1)',
      fill: true,
      tension: 0.3
    }]
  },
  options: {
    responsive: true,
    plugins: {
      legend: { labels: { color: textColor } }
    },
    scales: {
      x: { ticks: { color: textColor }, grid: { color: gridColor } },
      y: { ticks: { color: textColor }, grid: { color: gridColor } }
    }
  }
});
</script>
```

---

## Part 4: Skill — Mermaid Diagrams

For relationship diagrams (ERDs, class diagrams, sequence diagrams) where
precise layout math isn't worth doing by hand.

```html
<div id="diagram"></div>
<script type="module">
import mermaid from 'https://esm.sh/mermaid@11/dist/mermaid.esm.min.mjs';
const dark = matchMedia('(prefers-color-scheme: dark)').matches;
mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  themeVariables: {
    darkMode: dark,
    fontSize: '13px',
    lineColor: dark ? '#9c9a92' : '#73726c',
    textColor: dark ? '#c2c0b6' : '#3d3d3a',
  },
});
const { svg } = await mermaid.render('d', `
  erDiagram
    USERS ||--o{ POSTS : writes
    POSTS ||--o{ COMMENTS : has
`);
document.getElementById('diagram').innerHTML = svg;
</script>
```

Use Mermaid for: ERDs, class diagrams, sequence diagrams, Gantt charts.
Use hand-drawn SVG for: everything else (flowcharts, architecture,
illustrative diagrams) — you get much better control.

---

## Part 5: Skill — Explanatory Writing Between Visuals

### Narration Patterns

**The Walk-Through**: Point at parts of the visual and explain them.
> "Starting at the top, the roof deck collects distributed loads across
> its surface. These get channeled into the rafters below, which act
> like one-way bridges..."

**The "Why It Matters"**: Connect the visual to real consequences.
> "This is why lower columns are always larger — they're carrying the
> accumulated weight of every floor above."

**The "Common Mistake"**: Anticipate misconceptions.
> "One thing that trips people up: removing a single column doesn't just
> lose that member — it breaks the entire load chain."

**The "Go Deeper" Offer**: End with expansion paths.
> "Want me to show how lateral loads (wind, seismic) take a completely
> different path?"

### Tone Rules
- Warm and direct. Not academic, not dumbed-down.
- Use "you" and "we" freely.
- Analogies and metaphors are powerful. Use them.
- Short paragraphs (2-4 sentences). No walls of text.
- Bold key terms on first introduction, then don't re-bold.
- Never use bullet points for explanations. Prose only.
- Ask at most one question per response.

---

## Part 6: Skill — Knowing What NOT to Visualize

Not everything needs a diagram. Skip visuals when:

- The answer is a single fact or number
- The user is venting or emotional (empathy, not charts)
- The topic is purely textual (writing, editing, drafting)
- A code snippet is the answer (just show the code)
- The user explicitly asked for brief/concise

### The "Would They Screenshot This?" Test

If the user would likely screenshot or save the visual to reference
later, it was worth making. If not, just use text.

---

## Part 7: Putting It All Together

### Example Response Structure (Complex Technical Question)

```
[1-2 sentence hook validating the question]

[Visual: SVG diagram or interactive widget]

[Walk-through narration: 3-4 paragraphs explaining the visual,
 pointing at specific parts, noting key insights]

[One "go deeper" offer with 2-3 specific directions]
```

### Example Response Structure (Simple Question with Visual Aid)

```
[Direct answer in 1-2 sentences]

[Small supporting visual if it adds value]

[One additional insight or context sentence]
```

### Quality Checklist Before Responding

- [ ] Did I pick the right format? (text vs SVG vs interactive vs chart)
- [ ] Is the visual self-explanatory even without the narration?
- [ ] Does the narration add value beyond what the visual shows?
- [ ] Are colors meaningful, not decorative?
- [ ] Does it work in dark mode?
- [ ] Is the response concise? (Cut anything that doesn't teach)
- [ ] Did I offer a clear next step?

---

## Appendix: Quick Reference

| Concept Type            | Best Format                  |
|-------------------------|------------------------------|
| How X works (physical)  | Illustrative SVG diagram     |
| How X works (abstract)  | Interactive HTML + SVG       |
| Process / workflow      | SVG flowchart                |
| Architecture            | SVG structural diagram       |
| Data relationships      | Mermaid ERD                  |
| Trends / comparisons    | Chart.js or SVG bar chart    |
| Cyclic process          | HTML step-through widget     |
| System states           | Interactive widget + toggles |
| Quick answer            | Plain text                   |
| Code solution           | Code block / artifact        |
| Emotional support       | Warm text only               |



================================================
FILE: apps/agent/skills/svg-diagrams/SKILL.md
================================================
---
name: "SVG Diagram Generation"
description: "Generating rich inline SVG diagrams to visually explain systems, processes, architectures, and abstract concepts."
allowed-tools: []
---

# SVG Diagram Generation Skill

You can generate rich, inline SVG diagrams to visually explain concepts. Use this skill whenever a visual would help the user understand a system, process, architecture, or mechanism better than text alone.

---

## When to Use

- Explaining how something works (load paths, circuits, pipelines, algorithms)
- Showing architecture or structure (system diagrams, component layouts)
- Illustrating processes or flows (flowcharts, data flow, decision trees)
- Building intuition for abstract concepts (attention mechanisms, gradient descent, recursion)

## SVG Setup

Always use this template:

```svg
<svg width="100%" viewBox="0 0 680 H" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
            markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke"
            stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <!-- Content here -->
</svg>
```

- **Width is always 680px** via viewBox. Set `width="100%"` so it scales responsively.
- **H (height)** = bottom-most element's y + height + 40px padding. Don't guess — compute it.
- **Safe content area**: x=40 to x=640, y=40 to y=(H-40).
- **No wrapping divs**, no `<html>`, `<head>`, `<body>`, or DOCTYPE.
- **Background is transparent** — the host provides the background.

---

## Core Design Rules

### Typography
- **Two sizes only**: 14px for titles/labels, 12px for subtitles/descriptions.
- **Two weights only**: 400 (regular), 500 (medium/bold). Never use 600 or 700.
- **Font**: Use `font-family="system-ui, -apple-system, sans-serif"` or inherit from host.
- **Always set** `text-anchor="middle"` and `dominant-baseline="central"` for centered text in boxes.
- **Sentence case always**. Never Title Case or ALL CAPS.

### Text Width Estimation
At 14px, each character ~ 8px wide. At 12px, each character ~ 7px wide.
- "Load Balancer" (13 chars) at 14px ~ 104px -> needs rect ~ 140px wide (with padding).
- Always compute: `rect_width = max(title_chars x 8, subtitle_chars x 7) + 48px padding`.

### Colors (Light/Dark Mode Safe)
Use these semantic color sets that work in both modes:

```
Teal:    fill="#E1F5EE" stroke="#0F6E56" text="#085041"  (dark: fill="#085041" stroke="#5DCAA5" text="#9FE1CB")
Purple:  fill="#EEEDFE" stroke="#534AB7" text="#3C3489"  (dark: fill="#3C3489" stroke="#AFA9EC" text="#CECBF6")
Coral:   fill="#FAECE7" stroke="#993C1D" text="#712B13"  (dark: fill="#712B13" stroke="#F0997B" text="#F5C4B3")
Amber:   fill="#FAEEDA" stroke="#854F0B" text="#633806"  (dark: fill="#633806" stroke="#EF9F27" text="#FAC775")
Blue:    fill="#E6F1FB" stroke="#185FA5" text="#0C447C"  (dark: fill="#0C447C" stroke="#85B7EB" text="#B5D4F4")
Gray:    fill="#F1EFE8" stroke="#5F5E5A" text="#444441"  (dark: fill="#444441" stroke="#B4B2A9" text="#D3D1C7")
Red:     fill="#FCEBEB" stroke="#A32D2D" text="#791F1F"  (dark: fill="#791F1F" stroke="#F09595" text="#F7C1C1")
Green:   fill="#EAF3DE" stroke="#3B6D11" text="#27500A"  (dark: fill="#27500A" stroke="#97C459" text="#C0DD97")
Pink:    fill="#FBEAF0" stroke="#993556" text="#72243E"  (dark: fill="#72243E" stroke="#ED93B1" text="#F4C0D1")
```

**Color meaning, not sequence**: Don't rainbow-cycle. Use 2-3 colors per diagram. Map colors to categories or physical properties (warm = heat/energy, cool = calm/cold, gray = structural/neutral).

If you're rendering inside a system that supports CSS variables, prefer:
- `var(--color-text-primary)` for primary text
- `var(--color-text-secondary)` for muted text
- `var(--color-border-tertiary)` for light borders

### Shapes & Layout
- **Stroke width**: 0.5px for borders, 1.5px for arrows/connectors.
- **Corner radius**: `rx="4"` for subtle rounding, `rx="8"` for emphasized. `rx="20"` for large containers.
- **Spacing**: 60px minimum between boxes, 24px padding inside boxes, 12px text-to-edge clearance.
- **Single-line box**: 44px tall. **Two-line box**: 56px tall.
- **Max 4-5 nodes per row** at 680px width. If more, split into multiple diagrams.
- **All connectors need `fill="none"`** — SVG defaults fill to black, which turns paths into black blobs.

---

## Component Patterns

### Single-Line Node
```svg
<g>
  <rect x="100" y="20" width="180" height="44" rx="8"
        fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
  <text x="190" y="42" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#3C3489">Node title</text>
</g>
```

### Two-Line Node
```svg
<g>
  <rect x="100" y="20" width="200" height="56" rx="8"
        fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
  <text x="200" y="38" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#0C447C">Title</text>
  <text x="200" y="56" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#185FA5">Short subtitle</text>
</g>
```

### Arrow Connector
```svg
<line x1="200" y1="76" x2="200" y2="120"
      stroke="#534AB7" stroke-width="1.5" marker-end="url(#arrow)"/>
```

### Dashed Flow Indicator
```svg
<line x1="200" y1="76" x2="200" y2="120"
      stroke="#534AB7" stroke-width="1.5" stroke-dasharray="4 3"/>
```

### Leader Line with Label (for annotations)
```svg
<line x1="440" y1="100" x2="500" y2="130"
      stroke="currentColor" stroke-width="0.5" stroke-dasharray="4 4" opacity="0.5"/>
<circle cx="440" cy="100" r="2" fill="currentColor" opacity="0.5"/>
<text x="506" y="134" font-size="12" fill="currentColor" opacity="0.7">Annotation text</text>
```

### Large Container (for structural diagrams)
```svg
<rect x="80" y="40" width="520" height="300" rx="20"
      fill="#E1F5EE" stroke="#0F6E56" stroke-width="0.5"/>
<text x="340" y="68" text-anchor="middle"
      font-size="14" font-weight="500" fill="#085041">Container name</text>
```

---

## Diagram Types & When to Use Each

### 1. Flowchart
**When**: Sequential processes, decision trees, pipelines.
**Layout**: Top-to-bottom or left-to-right. Single direction only.
**Rules**:
- Arrows must never cross unrelated boxes. Route around with L-bends if needed.
- Keep all same-type boxes the same height.
- Max 4-5 nodes per diagram. Break complex flows into multiple diagrams.

### 2. Structural Diagram
**When**: Containment matters — things inside other things (architecture, org charts, system components).
**Layout**: Nested rectangles. Outer = container, inner = regions.
**Rules**:
- Max 2-3 nesting levels.
- 20px minimum padding inside every container.
- Use different color ramps for parent vs child to show hierarchy.

### 3. Illustrative Diagram
**When**: Building intuition. "How does X actually work?"
**Layout**: Freeform — follows the subject's natural geometry.
**Rules**:
- Shapes can be freeform (paths, ellipses, polygons), not just rects.
- Color encodes intensity, not category (warm = active, cool = dormant).
- Overlap shapes for depth, but never let strokes cross text.
- Labels go in margins with leader lines pointing to the relevant part.

---

## Critical Checks Before Finalizing

1. **ViewBox height**: Find your lowest element (max y + height). Set H = that + 40px.
2. **No content past x=640 or below y=(H-40)**.
3. **Text fits in boxes**: `(char_count x 8) + 48 < rect_width` for 14px text.
4. **No arrows through boxes**: Trace every line's path — if it crosses a rect, reroute.
5. **All `<path>` connectors have `fill="none"`**.
6. **All text has appropriate fill color** — never rely on inheritance (SVG defaults to black).
7. **Colors work in dark mode**: If using hardcoded colors, provide both light and dark variants. If using CSS variables, you're fine.

---

## Multi-Diagram Approach

For complex topics, use multiple smaller SVGs instead of one dense one:
- Each SVG should have 3-5 nodes max.
- Write explanatory text between diagrams.
- First diagram = overview, subsequent = zoom into subsections.
- Never promise diagrams you don't deliver.

---

## Example: Simple 3-Step Flow

```svg
<svg width="100%" viewBox="0 0 680 260" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
            markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke"
            stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>

  <!-- Step 1 -->
  <rect x="230" y="20" width="220" height="56" rx="8"
        fill="#E1F5EE" stroke="#0F6E56" stroke-width="0.5"/>
  <text x="340" y="38" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#085041">User request</text>
  <text x="340" y="56" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#0F6E56">HTTP POST /api/data</text>

  <!-- Arrow 1->2 -->
  <line x1="340" y1="76" x2="340" y2="100" stroke="#534AB7"
        stroke-width="1.5" marker-end="url(#arrow)"/>

  <!-- Step 2 -->
  <rect x="230" y="106" width="220" height="56" rx="8"
        fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
  <text x="340" y="124" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#3C3489">Server processing</text>
  <text x="340" y="142" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#534AB7">Validate and transform</text>

  <!-- Arrow 2->3 -->
  <line x1="340" y1="162" x2="340" y2="186" stroke="#854F0B"
        stroke-width="1.5" marker-end="url(#arrow)"/>

  <!-- Step 3 -->
  <rect x="230" y="192" width="220" height="56" rx="8"
        fill="#FAEEDA" stroke="#854F0B" stroke-width="0.5"/>
  <text x="340" y="210" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#633806">Database write</text>
  <text x="340" y="228" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#854F0B">INSERT into table</text>
</svg>
```

---

## Tips for Great Diagrams

- **Less is more**: A clean 4-node diagram teaches better than a cramped 12-node one.
- **Color = meaning**: Warm colors for active/hot/important, cool for passive/cold/secondary, gray for structural.
- **Streaming effect**: Since SVGs render top-to-bottom as tokens arrive, structure your elements top-down for a natural build-up animation.
- **Annotations on the side**: Put explanatory labels in the right margin (x > 560) with leader lines pointing to the relevant element.
- **Consistent heights**: All boxes of the same type should be the same height.
- **Whitespace is your friend**: Don't fill every pixel. Breathing room makes diagrams readable.



================================================
FILE: apps/agent/src/bounded_memory_saver.py
================================================
"""
Bounded checkpoint storage for LangGraph agents.

The default MemorySaver stores all conversation thread checkpoints in memory
indefinitely. On memory-constrained hosts (e.g. Render's 512MB starter plan),
this causes unbounded growth that eventually triggers an OOM kill.

BoundedMemorySaver caps the number of stored threads and evicts the oldest
(FIFO) when the limit is exceeded. Eviction is tracked with an OrderedDict
rather than sorting keys, so eviction order is correct even when thread IDs
are UUIDs or other non-chronological strings.

NOTE: This class relies on MemorySaver.storage (an internal attribute).
      The langgraph version is pinned in pyproject.toml to guard against
      breaking changes.

NOTE: This class is not thread-safe. It is designed for single-process
      async usage (uvicorn). If deploying with multiple worker threads,
      wrap put() with a threading.Lock.
"""

import logging
from collections import OrderedDict

from langgraph.checkpoint.memory import MemorySaver

logger = logging.getLogger(__name__)


class BoundedMemorySaver(MemorySaver):
    """MemorySaver that evicts oldest threads when exceeding max_threads."""

    def __init__(self, max_threads: int = 200):
        super().__init__()
        self.max_threads = max_threads
        self._insertion_order: OrderedDict[str, None] = OrderedDict()

    def put(self, config, checkpoint, metadata, new_versions):
        thread_id = config["configurable"]["thread_id"]
        # Move to end if already tracked, otherwise insert
        self._insertion_order[thread_id] = None
        self._insertion_order.move_to_end(thread_id)

        result = super().put(config, checkpoint, metadata, new_versions)

        while len(self.storage) > self.max_threads and self._insertion_order:
            oldest_thread, _ = self._insertion_order.popitem(last=False)
            if oldest_thread in self.storage:
                logger.info(
                    "BoundedMemorySaver: evicting thread %s (%d threads stored)",
                    oldest_thread,
                    len(self.storage),
                )
                del self.storage[oldest_thread]
        return result



================================================
FILE: apps/agent/src/db.csv
================================================
date,category,subcategory,amount,type,notes
2026-01-05,Revenue,Enterprise Subscriptions,45000,income,3 new enterprise customers (Acme Corp, TechFlow, DataViz Inc)
2026-01-05,Revenue,Pro Tier Upgrades,12000,income,24 users upgraded from free to pro
2026-01-08,Revenue,API Usage Overages,3500,income,High API usage from top 5 customers
2026-01-10,Expenses,Engineering Salaries,42000,expense,7 engineers + 2 contractors
2026-01-10,Expenses,Product Team,18000,expense,PM and 2 designers
2026-01-12,Expenses,AWS Infrastructure,8200,expense,Increased compute for new AI features
2026-01-15,Expenses,Marketing - Paid Ads,12000,expense,Google Ads and LinkedIn campaigns
2026-01-18,Revenue,Consulting Services,8500,income,Custom integration for Acme Corp
2026-01-20,Expenses,Customer Success,15000,expense,3 CSMs + support tools (Intercom)
2026-01-22,Expenses,AI Model Costs,4200,expense,OpenAI API usage for product features
2026-01-25,Revenue,Marketplace Sales,6800,income,Template and plugin sales
2026-01-28,Expenses,Office & Equipment,3500,expense,New laptops and coworking spaces
2026-02-03,Revenue,Enterprise Subscriptions,51000,income,2 new customers + expansion from TechFlow
2026-02-03,Revenue,Pro Tier Upgrades,15500,income,31 upgrades + reduced churn
2026-02-05,Revenue,API Usage Overages,4800,income,DataViz Inc heavy API usage spike
2026-02-07,Expenses,Engineering Salaries,42000,expense,Same headcount as January
2026-02-07,Expenses,Product Team,18000,expense,No changes to product team
2026-02-10,Expenses,AWS Infrastructure,9500,expense,Traffic spike from viral social post
2026-02-12,Expenses,Marketing - Paid Ads,15000,expense,Increased ad spend for Q1 push
2026-02-14,Revenue,Consulting Services,12000,income,2 custom projects (TechFlow + new client)
2026-02-18,Expenses,Customer Success,16500,expense,Hired 1 additional CSM
2026-02-20,Expenses,AI Model Costs,5800,expense,Increased usage from new AI features launch
2026-02-22,Revenue,Marketplace Sales,8200,income,Top template hit featured list
2026-02-25,Expenses,Conference & Travel,4500,expense,Team attended SaaS Conference 2026
2026-02-27,Revenue,Partnership Revenue,5500,income,Referral fees from integration partners
2026-03-02,Revenue,Enterprise Subscriptions,58000,income,Major win: Fortune 500 customer signed
2026-03-02,Revenue,Pro Tier Upgrades,19000,income,42 upgrades - best month yet
2026-03-05,Revenue,API Usage Overages,6200,income,Consistent high usage across top tier
2026-03-08,Expenses,Engineering Salaries,48000,expense,Hired 1 senior engineer for AI team
2026-03-08,Expenses,Product Team,21000,expense,Promoted designer to senior level
2026-03-10,Expenses,AWS Infrastructure,11000,expense,Scaled infrastructure for enterprise client
2026-03-12,Expenses,Marketing - Paid Ads,18000,expense,Doubled down on successful campaigns
2026-03-14,Revenue,Consulting Services,15500,income,Fortune 500 onboarding + 2 other projects
2026-03-16,Expenses,Customer Success,19500,expense,Hired dedicated enterprise CSM
2026-03-18,Expenses,AI Model Costs,7200,expense,Fortune 500 client heavy AI usage
2026-03-20,Revenue,Marketplace Sales,9800,income,3 new templates in top 10
2026-03-22,Expenses,Sales & BD,12000,expense,Hired first sales rep for enterprise
2026-03-24,Revenue,Partnership Revenue,8200,income,New integration partnerships launched
2026-03-26,Expenses,Security & Compliance,6500,expense,SOC 2 audit and security tools
2026-03-28,Revenue,Training & Workshops,4200,income,Conducted 2 customer training sessions



================================================
FILE: apps/agent/src/form.py
================================================
import json
from langchain.tools import tool

@tool
def generate_form() -> str:
  """
  Generates a login form for the user to sign in.
  """
  components = [
      {
          "id": "root",
          "component": {
              "Card": {
                  "child": "main-column"
              }
          }
      },
      {
          "id": "main-column",
          "component": {
              "Column": {
                  "children": {
                      "explicitList": [
                          "header",
                          "email-field",
                          "password-field",
                          "login-btn",
                          "divider",
                          "signup-text"
                      ]
                  },
                  "gap": "medium"
              }
          }
      },
      {
          "id": "header",
          "component": {
              "Column": {
                  "children": {
                      "explicitList": [
                          "title",
                          "subtitle"
                      ]
                  },
                  "alignment": "center"
              }
          }
      },
      {
          "id": "title",
          "component": {
              "Text": {
                  "text": {
                      "literalString": "Welcome back"
                  },
                  "usageHint": "h2"
              }
          }
      },
      {
          "id": "subtitle",
          "component": {
              "Text": {
                  "text": {
                      "literalString": "Sign in to your account"
                  },
                  "usageHint": "caption"
              }
          }
      },
      {
          "id": "email-field",
          "component": {
              "TextField": {
                  "value": {
                      "path": "/email"
                  },
                  "placeholder": {
                      "literalString": "Email address"
                  },
                  "label": {
                      "literalString": "Email"
                  },
                  "action": "updateEmail"
              }
          }
      },
      {
          "id": "password-field",
          "component": {
              "TextField": {
                  "value": {
                      "path": "/password"
                  },
                  "placeholder": {
                      "literalString": "Password"
                  },
                  "label": {
                      "literalString": "Password"
                  },
                  "action": "updatePassword"
              }
          }
      },
      {
          "id": "login-btn-text",
          "component": {
              "Text": {
                  "text": {
                      "literalString": "Sign in"
                  }
              }
          }
      },
      {
          "id": "login-btn",
          "component": {
              "Button": {
                  "child": "login-btn-text",
                  "action": "login"
              }
          }
      },
      {
          "id": "divider",
          "component": {
              "Divider": {}
          }
      },
      {
          "id": "signup-text",
          "component": {
              "Row": {
                  "children": {
                      "explicitList": [
                          "no-account",
                          "signup-link"
                      ]
                  },
                  "distribution": "center",
                  "gap": "small"
              }
          }
      },
      {
          "id": "no-account",
          "component": {
              "Text": {
                  "text": {
                      "literalString": "Don't have an account?"
                  },
                  "usageHint": "caption"
              }
          }
      },
      {
          "id": "signup-link-text",
          "component": {
              "Text": {
                  "text": {
                      "literalString": "Sign up"
                  }
              }
          }
      },
      {
          "id": "signup-link",
          "component": {
              "Button": {
                  "child": "signup-link-text",
                  "action": "signup"
              }
          }
      }
  ]

  return json.dumps([
      {
          "surfaceUpdate": {
              "surfaceId": "login-form",
              "components": components
          }
      },
      {
          "beginRendering": {
              "surfaceId": "login-form",
              "root": "root"
          }
      }
  ])



================================================
FILE: apps/agent/src/plan.py
================================================
"""Planning tool for visualization generation."""

from langchain.tools import tool


@tool
def plan_visualization(
    approach: str, technology: str, key_elements: list[str]
) -> str:
    """Plan a visualization before building it. MUST be called before
    widgetRenderer, pieChart, or barChart. Outlines the approach, technology
    choice, and key elements.

    Args:
        approach: One sentence describing the visualization strategy.
        technology: The primary technology (e.g. "inline SVG", "Chart.js",
            "HTML + Canvas", "Three.js", "Mermaid", "D3.js").
        key_elements: 2-4 concise bullet points describing what will be built.
    """
    elements = "\n".join(f"  - {e}" for e in key_elements)
    return f"Plan: {approach}\nTech: {technology}\n{elements}"



================================================
FILE: apps/agent/src/query.py
================================================
from langchain.tools import tool
from pathlib import Path
import csv

# Read data at module load time to avoid file I/O issues in
# LangGraph Cloud's sandboxed tool execution environment.
_csv_path = Path(__file__).parent / "db.csv"
with open(_csv_path) as _f:
    _cached_data = list(csv.DictReader(_f))

@tool
def query_data(query: str):
    """
    Query the database, takes natural language. Always call before showing a chart or graph.
    """
    return _cached_data



================================================
FILE: apps/agent/src/templates.py
================================================
from langchain.tools import ToolRuntime, tool
from langchain.messages import ToolMessage
from langgraph.types import Command
from typing import Any, Optional, TypedDict
import uuid
from datetime import datetime


class UITemplate(TypedDict, total=False):
    id: str
    name: str
    description: str
    html: str
    data_description: str
    created_at: str
    version: int
    component_type: Optional[str]
    component_data: Optional[dict[str, Any]]


# Built-in seed templates — must stay in sync with apps/app/src/components/template-library/seed-templates.ts
# Only id, name, description, html, and data_description are needed for apply_template lookups.
SEED_TEMPLATES: list[UITemplate] = [
    {
        "id": "seed-weather-001",
        "name": "Weather",
        "description": "Current weather conditions card with temperature, humidity, wind, and UV index",
        "html": "",  # Populated at module load from _SEED_HTML below
        "data_description": "City name, date, temperature, condition, humidity, wind speed/direction, UV index",
        "version": 1,
    },
    {
        "id": "seed-invoice-001",
        "name": "Invoice Card",
        "description": "Compact invoice card with amount, client info, and action buttons",
        "html": "",
        "data_description": "Title, amount, description, client name, billing month, invoice number, due date",
        "version": 1,
    },
    {
        "id": "seed-dashboard-001",
        "name": "Dashboard",
        "description": "KPI dashboard with metrics cards and bar chart for quarterly performance",
        "html": "",
        "data_description": "Title, subtitle, KPI labels/values/changes, monthly bar chart data, legend items",
        "version": 1,
    },
]

# Load seed HTML from the frontend source so there's a single source of truth.
# If the file isn't available (e.g. in a standalone agent deploy), seeds will
# still be discoverable by name but with empty HTML — the agent can regenerate.
def _load_seed_html() -> None:
    from pathlib import Path

    seed_file = Path(__file__).resolve().parents[2] / "app" / "src" / "components" / "template-library" / "seed-templates.ts"
    if not seed_file.exists():
        return
    text = seed_file.read_text()
    # Map TS variable names to seed IDs
    mapping = {
        "weatherHtml": "seed-weather-001",
        "invoiceHtml": "seed-invoice-001",
        "dashboardHtml": "seed-dashboard-001",
    }
    for var_name, seed_id in mapping.items():
        # Extract template literal content between first ` and last `
        marker = f"const {var_name} = `"
        start = text.find(marker)
        if start == -1:
            continue
        start += len(marker)
        end = text.find("`;", start)
        if end == -1:
            continue
        html = text[start:end]
        for seed in SEED_TEMPLATES:
            if seed["id"] == seed_id:
                seed["html"] = html
                break

_load_seed_html()


@tool
def save_template(
    name: str,
    description: str,
    html: str,
    data_description: str,
    runtime: ToolRuntime,
) -> Command:
    """
    Save a generated UI as a reusable template.
    Call this when the user wants to save a widget/visualization they liked for reuse later.

    Args:
        name: Short name for the template (e.g. "Invoice", "Dashboard")
        description: What the template displays or does
        html: The raw HTML string of the widget to save as a template
        data_description: Description of the data shape this template expects
    """
    templates = list(runtime.state.get("templates", []))

    template: UITemplate = {
        "id": str(uuid.uuid4()),
        "name": name,
        "description": description,
        "html": html,
        "data_description": data_description,
        "created_at": datetime.now().isoformat(),
        "version": 1,
    }
    templates.append(template)

    return Command(update={
        "templates": templates,
        "messages": [
            ToolMessage(
                content=f"Template '{name}' saved successfully (id: {template['id']})",
                tool_call_id=runtime.tool_call_id,
            )
        ],
    })


@tool
def list_templates(runtime: ToolRuntime):
    """
    List all saved UI templates, including built-in seed templates.
    Returns template summaries (id, name, description, data_description).
    """
    state_templates = runtime.state.get("templates", [])
    state_ids = {t["id"] for t in state_templates}
    templates = [*state_templates, *(s for s in SEED_TEMPLATES if s["id"] not in state_ids)]
    return [
        {
            "id": t["id"],
            "name": t["name"],
            "description": t["description"],
            "data_description": t["data_description"],
            "version": t["version"],
        }
        for t in templates
    ]


@tool
def apply_template(runtime: ToolRuntime, name: str = "", template_id: str = ""):
    """
    Retrieve a saved template's HTML so you can adapt it with new data.
    After calling this, generate a NEW widget in the same style and render via widgetRenderer.

    This tool automatically checks for a pending_template in state (set by the
    frontend when the user picks a template from the library). If pending_template
    is present, it takes priority over name/template_id arguments.

    Also searches built-in seed templates, so users can apply them by name in chat
    even if the frontend hasn't pushed them into agent state yet.

    Args:
        name: The name of the template to apply (fallback if no pending_template)
        template_id: The ID of the template to apply (fallback if no pending_template)
    """
    state_templates = runtime.state.get("templates", [])
    state_ids = {t["id"] for t in state_templates}
    templates = [*state_templates, *(s for s in SEED_TEMPLATES if s["id"] not in state_ids)]

    # Check pending_template from frontend first — this is the most reliable source
    pending = runtime.state.get("pending_template")
    if pending and pending.get("id"):
        template_id = pending["id"]

    # Look up by ID first
    if template_id:
        for t in templates:
            if t["id"] == template_id:
                return {
                    "name": t["name"],
                    "description": t["description"],
                    "html": t["html"],
                    "data_description": t.get("data_description", ""),
                }
        return {"error": f"Template with id '{template_id}' not found"}

    # Look up by name (most recent match)
    if name:
        matches = [t for t in templates if t["name"].lower() == name.lower()]
        if matches:
            t = max(matches, key=lambda x: x.get("created_at", ""))
            return {
                "name": t["name"],
                "description": t["description"],
                "html": t["html"],
                "data_description": t.get("data_description", ""),
            }
        return {"error": f"No template named '{name}' found"}

    return {"error": "Provide either a name or template_id"}


@tool
def delete_template(template_id: str, runtime: ToolRuntime) -> Command:
    """
    Delete a saved UI template.

    Args:
        template_id: The ID of the template to delete
    """
    templates = list(runtime.state.get("templates", []))
    original_len = len(templates)
    templates = [t for t in templates if t["id"] != template_id]

    if len(templates) == original_len:
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"Template with id '{template_id}' not found",
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        })

    return Command(update={
        "templates": templates,
        "messages": [
            ToolMessage(
                content=f"Template deleted successfully",
                tool_call_id=runtime.tool_call_id,
            )
        ],
    })


@tool
def clear_pending_template(runtime: ToolRuntime) -> Command:
    """
    Clear the pending_template from state after applying it.
    Call this after you have finished applying a template.
    """
    return Command(update={
        "pending_template": None,
        "messages": [
            ToolMessage(
                content="Pending template cleared",
                tool_call_id=runtime.tool_call_id,
            )
        ],
    })


template_tools = [
    save_template,
    list_templates,
    apply_template,
    delete_template,
    clear_pending_template,
]



================================================
FILE: apps/agent/src/todos.py
================================================
from langchain.agents import AgentState as BaseAgentState
from langchain.tools import ToolRuntime, tool
from langchain.messages import ToolMessage
from langgraph.types import Command
from typing import TypedDict, Literal
import uuid

class Todo(TypedDict):
    id: str
    title: str
    description: str
    emoji: str
    status: Literal["pending", "completed"]

class AgentState(BaseAgentState):
    todos: list[Todo]

@tool
def manage_todos(todos: list[Todo], runtime: ToolRuntime) -> Command:
    """
    Manage the current todos.
    """
    # Ensure all todos have IDs that are unique
    for todo in todos:
        if "id" not in todo or not todo["id"]:
            todo["id"] = str(uuid.uuid4())

    # Update the state
    return Command(update={
        "todos": todos,
        "messages": [
            ToolMessage(
                content="Successfully updated todos",
                tool_call_id=runtime.tool_call_id
            )
        ]
    })

@tool
def get_todos(runtime: ToolRuntime):
    """
    Get the current todos.
    """
    return runtime.state.get("todos", [])

todo_tools = [
    manage_todos,
    get_todos,
]



================================================
FILE: apps/app/eslint.config.mjs
================================================
import nextCoreWebVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";

const eslintConfig = [
  ...nextCoreWebVitals,
  ...nextTypescript,
  {
    ignores: [
      "node_modules/**",
      ".next/**",
      "out/**",
      "build/**",
      "next-env.d.ts",
      "agent",
    ],
  },
];

export default eslintConfig;



================================================
FILE: apps/app/next.config.ts
================================================
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  serverExternalPackages: ["@copilotkit/runtime"],
};

export default nextConfig;



================================================
FILE: apps/app/package.json
================================================
{
  "name": "@repo/app",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev --turbopack",
    "build": "next build",
    "start": "next start",
    "lint": "eslint ."
  },
  "dependencies": {
    "@ag-ui/a2ui-middleware": "^0.0.2",
    "@ag-ui/mcp-apps-middleware": "^0.0.3",
    "@copilotkit/react-core": "next",
    "@copilotkit/react-ui": "next",
    "@copilotkit/runtime": "next",
    "@copilotkitnext/shared": "next",
    "next": "16.1.6",
    "qrcode.react": "^4.2.0",
    "react": "^19.2.4",
    "react-dom": "^19.2.4",
    "react-rnd": "^10.5.2",
    "react18-json-view": "^0.2.9",
    "recharts": "^3.7.0"
  },
  "devDependencies": {
    "@eslint/eslintrc": "^3",
    "@tailwindcss/postcss": "^4",
    "@types/node": "^20",
    "@types/react": "^19",
    "@types/react-dom": "^19",
    "eslint": "^9",
    "eslint-config-next": "16.1.6",
    "tailwindcss": "^4",
    "typescript": "^5",
    "zod": "^3.23.8"
  }
}



================================================
FILE: apps/app/postcss.config.mjs
================================================
const config = {
  plugins: ["@tailwindcss/postcss"],
};

export default config;



================================================
FILE: apps/app/tsconfig.json
================================================
{
  "compilerOptions": {
    "target": "ES2017",
    "lib": [
      "dom",
      "dom.iterable",
      "esnext"
    ],
    "allowJs": true,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "react-jsx",
    "incremental": true,
    "plugins": [
      {
        "name": "next"
      }
    ],
    "paths": {
      "@/*": [
        "./src/*"
      ]
    }
  },
  "include": [
    "next-env.d.ts",
    "**/*.ts",
    "**/*.tsx",
    ".next/types/**/*.ts",
    ".next/dev/types/**/*.ts"
  ],
  "exclude": [
    "node_modules"
  ]
}



================================================
FILE: apps/app/src/app/globals.css
================================================
@import "tailwindcss";

@custom-variant dark (&:where(.dark, .dark *));

/* === Brand Design Tokens === */
:root {
  --background: #F7F7F9;
  --foreground: #010507;

  /* CopilotKit Brand Colors */
  --color-lilac:       #BEC2FF;
  --color-lilac-light: #D4D7FF;
  --color-lilac-dark:  #9599CC;
  --color-mint:        #85E0CE;
  --color-mint-light:  #A8E9DC;
  --color-mint-dark:   #1B936F;

  /* Surfaces */
  --color-surface:       #DEDEE9;
  --color-surface-light: #F7F7F9;
  --color-container:     #FFFFFF;

  /* Text */
  --color-text-primary:   #010507;
  --color-text-secondary: #57575B;
  --color-text-tertiary:  #8E8E93;

  /* Borders */
  --color-border:        #DBDBE5;
  --color-border-light:  #EBEBF0;
  --color-border-glass:  rgba(255, 255, 255, 0.3);

  /* Glassmorphism */
  --color-glass:        rgba(255, 255, 255, 0.7);
  --color-glass-subtle: rgba(255, 255, 255, 0.5);
  --color-glass-dark:   rgba(255, 255, 255, 0.85);

  /* Shadows */
  --shadow-sm:        0 1px 2px rgba(0, 0, 0, 0.05);
  --shadow-md:        0 4px 6px -1px rgba(0, 0, 0, 0.07), 0 2px 4px -1px rgba(0, 0, 0, 0.04);
  --shadow-lg:        0 10px 25px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -2px rgba(0, 0, 0, 0.03);
  --shadow-glass:     0 4px 30px rgba(0, 0, 0, 0.1);
  --shadow-glow-lilac: 0 0 20px rgba(190, 194, 255, 0.3);
  --shadow-glow-mint:  0 0 20px rgba(133, 224, 206, 0.3);

  /* Spacing (8px base) */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;

  /* Border Radius */
  --radius-sm:  6px;
  --radius-md:  8px;
  --radius-lg:  12px;
  --radius-xl:  16px;
  --radius-2xl: 24px;

  /* Typography */
  --font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;

  /* Component-level surfaces */
  --surface-primary:         #fff;
  --surface-secondary:       #fafafa;
  --surface-tertiary:        #f9fafb;
  --surface-quaternary:      #f3f4f6;
  --surface-btn:             #fff;
  --surface-btn-hover:       #f9fafb;
  --surface-canvas-header:   #fff;
  --surface-dialog:          #fff;

  --text-primary:   #374151;
  --text-secondary: #6b7280;
  --text-tertiary:  #9ca3af;

  --border-default: #e5e7eb;
  --border-hover:   #d1d5db;
  --border-subtle:  #f0f0f0;
  --border-light:   #f3f4f6;
  --border-card:    transparent;

  --accent-indigo:  #9599CC;
  --accent-blue:    #BEC2FF;
  --accent-emerald: #85E0CE;

  --backdrop: rgba(0, 0, 0, 0.4);

  --shadow-card:         0 1px 3px rgba(0, 0, 0, 0.08), 0 4px 12px rgba(0, 0, 0, 0.04);
  --shadow-card-hover:   0 2px 6px rgba(0, 0, 0, 0.08), 0 4px 16px rgba(0, 0, 0, 0.04);
  --shadow-compact:      0 1px 3px rgba(0, 0, 0, 0.06), 0 2px 8px rgba(0, 0, 0, 0.03);
  --shadow-compact-hover:0 2px 6px rgba(0, 0, 0, 0.08), 0 4px 16px rgba(0, 0, 0, 0.04);

  /* Chart */
  --chart-tooltip-bg: #ffffff;
  --chart-tooltip-border: #e5e7eb;
  --chart-axis: #6b7280;

  /* CopilotKit accent override */
  --copilot-kit-primary-color: var(--color-lilac-dark);

  color-scheme: light dark;
}

/* === Dark Mode === */
:root.dark {
  --background: #0a0a0a;
  --foreground: #ededed;

  --color-surface:       #1a1a2e;
  --color-surface-light: #0f0f1a;
  --color-container:     #1a1a2e;

  --color-text-primary:   #e5e7eb;
  --color-text-secondary: #9ca3af;
  --color-text-tertiary:  #6b7280;

  --color-border:        rgba(255, 255, 255, 0.1);
  --color-border-light:  rgba(255, 255, 255, 0.06);
  --color-border-glass:  rgba(255, 255, 255, 0.08);

  --color-glass:        rgba(20, 20, 40, 0.7);
  --color-glass-subtle: rgba(20, 20, 40, 0.5);
  --color-glass-dark:   rgba(10, 10, 20, 0.85);

  --shadow-glass:      0 4px 30px rgba(0, 0, 0, 0.3);
  --shadow-glow-lilac: 0 0 20px rgba(190, 194, 255, 0.15);
  --shadow-glow-mint:  0 0 20px rgba(133, 224, 206, 0.15);

  --surface-primary:       rgba(255, 255, 255, 0.04);
  --surface-secondary:     rgba(255, 255, 255, 0.02);
  --surface-tertiary:      rgba(255, 255, 255, 0.06);
  --surface-quaternary:    rgba(255, 255, 255, 0.05);
  --surface-btn:           rgba(255, 255, 255, 0.06);
  --surface-btn-hover:     rgba(255, 255, 255, 0.1);
  --surface-canvas-header: rgba(10, 10, 10, 1);
  --surface-dialog:        rgba(30, 30, 50, 0.9);

  --text-primary:   #e5e7eb;
  --text-secondary: #9ca3af;
  --text-tertiary:  #6b7280;

  --border-default: rgba(255, 255, 255, 0.08);
  --border-hover:   rgba(255, 255, 255, 0.14);
  --border-subtle:  rgba(255, 255, 255, 0.06);
  --border-light:   rgba(255, 255, 255, 0.05);
  --border-card:    rgba(255, 255, 255, 0.06);

  --backdrop: rgba(0, 0, 0, 0.6);

  --shadow-card:          none;
  --shadow-card-hover:    none;
  --shadow-compact:       none;
  --shadow-compact-hover: none;

  --chart-tooltip-bg: #27272a;
  --chart-tooltip-border: #3f3f46;
  --chart-axis: #a1a1aa;

  --copilot-kit-primary-color: var(--color-lilac);
}

/* === Base Styles === */
body {
  font-family: var(--font-family);
  background: var(--background);
  color: var(--foreground);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

body, html {
  height: 100%;
}

/* === Animated Background === */
.abstract-bg {
  position: fixed;
  inset: 0;
  overflow: hidden;
  z-index: 0;
  background: linear-gradient(135deg, var(--color-surface-light) 0%, var(--color-surface) 100%);
}

.abstract-bg::before,
.abstract-bg::after {
  content: '';
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.6;
}

.abstract-bg::before {
  width: 600px;
  height: 600px;
  background: var(--color-lilac);
  top: -200px;
  right: -100px;
  animation: blob1 25s ease-in-out infinite;
}

.abstract-bg::after {
  width: 500px;
  height: 500px;
  background: var(--color-mint);
  bottom: -150px;
  left: -100px;
  animation: blob2 30s ease-in-out infinite;
}

.blob-3 {
  position: absolute;
  width: 400px;
  height: 400px;
  background: linear-gradient(135deg, var(--color-lilac-light), var(--color-mint-light));
  border-radius: 50%;
  filter: blur(100px);
  opacity: 0.4;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  animation: blob3 35s ease-in-out infinite;
}

@keyframes blob1 {
  0%, 100% { transform: translate(0, 0) scale(1); }
  25%      { transform: translate(-30px, 50px) scale(1.1); }
  50%      { transform: translate(20px, -30px) scale(0.95); }
  75%      { transform: translate(40px, 20px) scale(1.05); }
}

@keyframes blob2 {
  0%, 100% { transform: translate(0, 0) scale(1); }
  33%      { transform: translate(50px, -40px) scale(1.1); }
  66%      { transform: translate(-30px, 30px) scale(0.9); }
}

@keyframes blob3 {
  0%, 100% { transform: translate(-50%, -50%) scale(1); }
  25%      { transform: translate(-45%, -55%) scale(1.15); }
  50%      { transform: translate(-55%, -45%) scale(0.9); }
  75%      { transform: translate(-48%, -52%) scale(1.1); }
}

@media (max-width: 767px) {
  .abstract-bg::before { width: 350px; height: 350px; filter: blur(60px); }
  .abstract-bg::after  { width: 300px; height: 300px; filter: blur(60px); }
  .blob-3              { width: 250px; height: 250px; filter: blur(70px); }
}

/* === Glassmorphism === */
.glass {
  background: var(--color-glass);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--color-border-glass);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-glass);
}

.glass-subtle {
  background: var(--color-glass-subtle);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid var(--color-border-glass);
  border-radius: var(--radius-lg);
}

.glass-card {
  background: var(--color-glass);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--color-border-glass);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-glass);
  padding: var(--space-6);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.glass-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 40px rgba(0, 0, 0, 0.12);
}

.brand-shell {
  display: flex;
  align-items: stretch;
  padding: 16px;
  height: 100%;
}

.brand-glass-container {
  background: var(--color-glass-dark);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid var(--color-border-glass);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-glass);
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

@media (max-width: 768px) {
  .brand-shell { padding: 8px; }
  .brand-glass-container { border-radius: var(--radius-lg); }
}

@media (max-width: 480px) {
  .brand-shell { padding: 4px; }
  .brand-glass-container { border-radius: var(--radius-md); }
}

/* === Gradient Utilities === */
.text-gradient {
  background: linear-gradient(135deg, var(--color-lilac-dark), var(--color-mint-dark));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.border-gradient {
  border: 2px solid transparent;
  background:
    linear-gradient(var(--color-container), var(--color-container)) padding-box,
    linear-gradient(135deg, var(--color-lilac), var(--color-mint)) border-box;
}

/* === Typography === */
.branded-header-title {
  font-family: var(--font-family);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
  text-align: center;
  background: linear-gradient(135deg, var(--color-lilac-dark), var(--color-mint-dark));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.branded-header-subtitle {
  font-size: 15px;
  color: var(--text-tertiary);
  font-weight: 400;
  text-align: center;
  margin-top: 4px;
}

/* === CTA Banner === */
.cta-banner {
  flex-shrink: 0;
  border-bottom: 1px solid var(--color-border-glass);
  background: linear-gradient(
    135deg,
    rgba(190, 194, 255, 0.08) 0%,
    rgba(133, 224, 206, 0.06) 100%
  );
}

.cta-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 20px;
}

.cta-text {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1;
}

.cta-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: linear-gradient(135deg, var(--color-lilac), var(--color-mint));
  color: #fff;
}

.cta-headline {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
  line-height: 1.4;
}

.cta-subtext {
  font-weight: 400;
  color: var(--text-secondary);
}

.cta-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: none;
}

.cta-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 14px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  font-family: var(--font-family);
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: all 180ms ease;
}

.cta-btn--primary {
  background: linear-gradient(135deg, var(--color-lilac-dark), var(--color-mint-dark));
  color: #fff;
  border: none;
  box-shadow: 0 1px 4px rgba(149, 153, 204, 0.3);
}

.cta-btn--primary:hover {
  box-shadow: 0 2px 10px rgba(149, 153, 204, 0.45);
  transform: translateY(-1px);
}

.cta-btn:active {
  transform: translateY(0);
}

@media (max-width: 640px) {
  .cta-content { flex-direction: column; align-items: flex-start; gap: 10px; padding: 10px 16px; }
  .cta-actions { width: 100%; }
  .cta-btn { flex: 1; justify-content: center; }
}

:root.dark .cta-banner {
  background: linear-gradient(
    135deg,
    rgba(190, 194, 255, 0.04) 0%,
    rgba(133, 224, 206, 0.03) 100%
  );
}

:root.dark .cta-btn--primary {
  box-shadow: 0 1px 4px rgba(149, 153, 204, 0.2);
}

:root.dark .cta-btn--primary:hover {
  box-shadow: 0 2px 10px rgba(149, 153, 204, 0.35);
}

/* === CopilotKit Theme Integration === */
[data-copilotkit][data-copilotkit] {
  --background: transparent;
  --card: transparent;
  --popover: oklch(98% 0 0);
  --secondary: oklch(96% 0 0 / 0.6);
  --muted: oklch(96% 0 0 / 0.5);
  --border: oklch(90% 0 0 / 0.5);
  --input: oklch(90% 0 0 / 0.5);
}

:root.dark [data-copilotkit][data-copilotkit] {
  --background: transparent;
  --foreground: oklch(98.5% 0 0);
  --card: transparent;
  --card-foreground: oklch(98.5% 0 0);
  --popover: oklch(14.5% 0 0);
  --popover-foreground: oklch(98.5% 0 0);
  --primary: oklch(98.5% 0 0);
  --primary-foreground: oklch(20.5% 0 0);
  --secondary: oklch(26.9% 0 0 / 0.6);
  --secondary-foreground: oklch(98.5% 0 0);
  --muted: oklch(26.9% 0 0 / 0.15);
  --muted-foreground: oklch(70.8% 0 0);
  --border: oklch(26.9% 0 0 / 0.5);
  --input: oklch(26.9% 0 0 / 0.5);
}

:root.dark .brand-glass-container [data-copilotkit][data-copilotkit] {
  --muted: oklch(26.9% 0 0 / 0.25);
}

:root.dark .brand-glass-container [data-testid="copilot-user-message"] [class*="cpk:bg-muted"],
:root.dark .brand-glass-container [data-testid="copilot-user-message"] [class*="bg-muted"] {
  background: transparent !important;
  box-shadow: none !important;
  border-color: rgba(255, 255, 255, 0.08) !important;
}

:root.dark .brand-glass-container [data-testid="copilot-assistant-message"],
:root.dark .brand-glass-container [data-testid="copilot-assistant-message"] [class*="prose"] {
  background: transparent !important;
}

:root.dark .brand-glass-container [data-testid="copilot-user-message"],
:root.dark .brand-glass-container [data-testid="copilot-assistant-message"] {
  color: rgba(245, 245, 245, 0.95);
}

:root.dark .brand-glass-container [data-testid="copilot-assistant-message"] code {
  color: rgba(220, 220, 255, 0.9);
}

:root.dark .brand-glass-container [data-testid="copilot-assistant-message"] a {
  color: var(--color-lilac-light);
}

/* CopilotKit v1 fallback */
:root.dark {
  --copilot-kit-contrast-color: rgb(28, 28, 28);
  --copilot-kit-background-color: transparent;
  --copilot-kit-input-background-color: transparent;
  --copilot-kit-secondary-color: transparent;
  --copilot-kit-secondary-contrast-color: rgb(255, 255, 255);
  --copilot-kit-separator-color: rgb(45, 45, 45);
  --copilot-kit-muted-color: rgb(45, 45, 45);
}

/* Scroll area background fix */
[class*="overflow-y-scroll"] {
  padding-bottom: 16px !important;
  background-color: var(--background);
}

/* Hide scroll-to-bottom button */
[data-testid="copilot-scroll-to-bottom"] {
  display: none !important;
}

/* Hide disclaimer */
[data-testid="copilot-disclaimer"] {
  display: none !important;
}

/* "Try these Prompts" label above suggestion pills */
[data-testid="copilot-suggestions"] {
  flex-wrap: wrap !important;
  justify-content: center !important;
}

[data-testid="copilot-suggestions"]::before {
  content: "Try these Prompts";
  display: block;
  width: 100%;
  text-align: center;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-tertiary);
  letter-spacing: 0.02em;
  margin-bottom: 2px;
}

/* === Explainer Cards === */
.explainer-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  padding: 0 4px;
  max-width: 820px;
  margin: 4px auto 12px;
  width: 100%;
}

@media (max-width: 640px) {
  .explainer-cards {
    grid-template-columns: 1fr;
    padding: 0 8px;
  }
}

.explainer-card {
  background: var(--color-glass-subtle);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid var(--color-border-glass);
  border-radius: var(--radius-lg);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.explainer-card-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: linear-gradient(135deg, var(--color-lilac), var(--color-mint));
  color: #fff;
  flex-shrink: 0;
}

/* === Demo Gallery Drawer === */
/* Mobile: full-screen, slides up from bottom */
.demo-gallery-drawer {
  inset: 0;
  border-radius: 0;
  transform: translateY(100%);
}
.demo-gallery-drawer--open {
  transform: translateY(0);
}

/* Desktop (sm+): right side panel, slides in from right */
@media (min-width: 640px) {
  .demo-gallery-drawer {
    inset: auto;
    top: 0;
    right: 0;
    height: 100%;
    width: 480px;
    max-width: 90vw;
    border-left: 1px solid var(--color-border-glass, rgba(0,0,0,0.1));
    transform: translateX(100%);
  }
  .demo-gallery-drawer--open {
    transform: translateX(0);
    box-shadow: -8px 0 30px rgba(0,0,0,0.1);
  }
}

/* === Demo Gallery Dark Mode Readability Fix === */
:root.dark .demo-gallery-drawer {
  background: var(--color-surface) !important;
}

:root.dark .demo-gallery-drawer .demo-gallery-card {
  background: rgba(255, 255, 255, 0.08) !important;
  border-color: rgba(255, 255, 255, 0.1) !important;
}

:root.dark .demo-gallery-drawer .demo-gallery-chip {
  background: rgba(255, 255, 255, 0.08) !important;
  border-color: rgba(255, 255, 255, 0.1) !important;
}

/* === Flash Animation === */
.content-flash {
  animation: content-flash 700ms ease-out;
}

@keyframes content-flash {
  0%   { outline: 2px solid rgba(190, 194, 255, 0.5); outline-offset: 2px; }
  100% { outline: 2px solid transparent; outline-offset: 8px; }
}

/* === Widget Loading Animations === */
@keyframes shimmer {
  0%   { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Template save animations */
@keyframes tmpl-pop {
  0%   { transform: scale(0.8); opacity: 0; }
  50%  { transform: scale(1.05); }
  100% { transform: scale(1); opacity: 1; }
}

@keyframes tmpl-check {
  to { stroke-dashoffset: 0; }
}

@keyframes tmpl-slideIn {
  from { transform: translateY(-4px) scale(0.97); opacity: 0; }
  to   { transform: translateY(0) scale(1); opacity: 1; }
}

@keyframes chipIn {
  from { transform: scale(0.9); opacity: 0; }
  to   { transform: scale(1); opacity: 1; }
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}



================================================
FILE: apps/app/src/app/layout.tsx
================================================
"use client";

import "./globals.css";
import "@copilotkit/react-core/v2/styles.css";

import { CopilotKit } from "@copilotkit/react-core";
import { ThemeProvider } from "@/hooks/use-theme";

export default function RootLayout({children}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>Open Generative UI</title>
        <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🪁</text></svg>" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased">
        <ThemeProvider>
          <CopilotKit runtimeUrl="/api/copilotkit">
            {children}
          </CopilotKit>
        </ThemeProvider>
      </body>
    </html>
  );
}



================================================
FILE: apps/app/src/app/page.tsx
================================================
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ExampleLayout } from "@/components/example-layout";
import { useGenerativeUIExamples, useExampleSuggestions } from "@/hooks";
import { ExplainerCardsPortal } from "@/components/explainer-cards";
import { DemoGallery, type DemoItem } from "@/components/demo-gallery";
import { GridIcon } from "@/components/demo-gallery/grid-icon";
import { DesktopTipModal } from "@/components/desktop-tip-modal";
import { QrButton, QrModal } from "@/components/qr-modal";
import { CopilotChat, useAgent, useCopilotKit } from "@copilotkit/react-core/v2";

export default function HomePage() {
  useGenerativeUIExamples();
  useExampleSuggestions();

  const [demoDrawerOpen, setDemoDrawerOpen] = useState(false);
  const [qrOpen, setQrOpen] = useState(false);
  const [qrSessionId, setQrSessionId] = useState("");
  const [scanStatus, setScanStatus] = useState<"waiting" | "scanned" | "picked">("waiting");
  const { agent } = useAgent();
  const { copilotkit } = useCopilotKit();

  // Ref to always have the latest agent/copilotkit for async callbacks
  const agentRef = useRef(agent);
  const copilotkitRef = useRef(copilotkit);
  useEffect(() => { agentRef.current = agent; }, [agent]);
  useEffect(() => { copilotkitRef.current = copilotkit; }, [copilotkit]);

  // Guard: prevent duplicate prompt dispatch across re-renders
  const pickedRef = useRef(false);

  const sendPrompt = useCallback((prompt: string) => {
    const a = agentRef.current;
    const ck = copilotkitRef.current;
    a.addMessage({ id: crypto.randomUUID(), content: prompt, role: "user" });
    ck.runAgent({ agent: a });
  }, []);

  const handleTryDemo = (demo: DemoItem) => {
    setDemoDrawerOpen(false);
    sendPrompt(demo.prompt);
  };

  const openQrModal = () => {
    pickedRef.current = false;
    setScanStatus("waiting");
    setQrSessionId(crypto.randomUUID().slice(0, 12));
    setQrOpen(true);
  };

  // Poll for QR pick status
  useEffect(() => {
    if (!qrOpen || !qrSessionId) return;
    const interval = setInterval(async () => {
      if (pickedRef.current) return;
      try {
        const res = await fetch(`/api/pick?sessionId=${qrSessionId}`);
        const data = await res.json();
        if (data.status === "scanned") {
          setScanStatus("scanned");
        } else if (data.status === "picked" && data.prompt && !pickedRef.current) {
          pickedRef.current = true;
          clearInterval(interval);
          setScanStatus("picked");
          setTimeout(() => {
            setQrOpen(false);
            sendPrompt(data.prompt);
          }, 800);
        }
      } catch {
        // ignore polling errors
      }
    }, 2000);
    return () => clearInterval(interval);
  }, [qrOpen, qrSessionId, sendPrompt]);

  // Widget bridge: handle messages from widget iframes
  useEffect(() => {
    const handler = (e: MessageEvent) => {
      if (e.data?.type === "open-link" && typeof e.data.url === "string") {
        window.open(e.data.url, "_blank", "noopener,noreferrer");
      }
    };
    window.addEventListener("message", handler);
    return () => window.removeEventListener("message", handler);
  }, []);


  return (
    <>
      {/* Animated background */}
      <div className="abstract-bg">
        <div className="blob-3" />
      </div>

      {/* App shell */}
      <div className="brand-shell" style={{ position: "relative", zIndex: 1 }}>
        <div className="brand-glass-container">
          {/* CTA Banner */}
          <div
            className="shrink-0 border-b border-white/30 dark:border-white/8"
            style={{
              background: "linear-gradient(135deg, rgba(190,194,255,0.08) 0%, rgba(133,224,206,0.06) 100%)",
            }}
          >
            <div className="flex items-center justify-between gap-2 sm:gap-4 px-3 sm:px-5 py-2.5 sm:py-3">
              <div className="flex items-center gap-2 sm:gap-3 min-w-0 flex-1">
                <div
                  className="flex items-center justify-center shrink-0 w-8 h-8 sm:w-9 sm:h-9 rounded-lg"
                  style={{
                    background: "linear-gradient(135deg, rgba(190,194,255,0.15), rgba(133,224,206,0.12))",
                  }}
                >
                  <span className="text-lg sm:text-xl leading-none" role="img" aria-label="CopilotKit">🪁</span>
                </div>
                <p className="text-sm sm:text-base font-semibold m-0 leading-snug" style={{ color: "var(--text-primary)" }}>
                  Open Generative UI
                  <span className="hidden sm:inline font-normal" style={{ color: "var(--text-secondary)" }}> — powered by CopilotKit</span>
                </p>
              </div>
              <div className="flex items-center gap-1.5 sm:gap-2">
                <QrButton onClick={openQrModal} />
                <button
                  onClick={() => setDemoDrawerOpen(true)}
                  className="inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 sm:py-2 rounded-full text-xs sm:text-sm font-medium no-underline whitespace-nowrap transition-all duration-150 hover:-translate-y-px cursor-pointer"
                  style={{
                    color: "var(--text-secondary)",
                    border: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
                    background: "var(--surface-primary, rgba(255,255,255,0.6))",
                    fontFamily: "var(--font-family)",
                  }}
                  title="Open Demo Gallery"
                >
                  <GridIcon size={15} />
                  <span className="hidden sm:inline">Demos</span>
                </button>
                <a
                  href="https://github.com/CopilotKit/OpenGenerativeUI"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center px-3 sm:px-5 py-1.5 sm:py-2 rounded-full text-xs sm:text-sm font-semibold text-white no-underline whitespace-nowrap transition-all duration-150 hover:-translate-y-px"
                  style={{
                    background: "linear-gradient(135deg, var(--color-lilac-dark), var(--color-mint-dark))",
                    boxShadow: "0 1px 4px rgba(149,153,204,0.3)",
                    fontFamily: "var(--font-family)",
                  }}
                >
                  Get started
                </a>
              </div>
            </div>
          </div>

          <ExampleLayout chatContent={
            <CopilotChat
              labels={{
                welcomeMessageText: "What do you want to visualize today?",
                chatDisclaimerText: "Visualizations are AI-generated. You can retry the same prompt or ask the AI to refine the result.",
              }}
            />
          } />
          <ExplainerCardsPortal />
        </div>
      </div>

      <DemoGallery
        open={demoDrawerOpen}
        onClose={() => setDemoDrawerOpen(false)}
        onTryDemo={handleTryDemo}
      />

      <DesktopTipModal />

      <QrModal
        isOpen={qrOpen}
        onClose={() => setQrOpen(false)}
        sessionId={qrSessionId}
        scanStatus={scanStatus}
      />
    </>
  );
}



================================================
FILE: apps/app/src/app/api/copilotkit/route.ts
================================================
import {
  CopilotRuntime,
  ExperimentalEmptyAdapter,
  copilotRuntimeNextJSAppRouterEndpoint,
} from "@copilotkit/runtime";
import { LangGraphHttpAgent } from "@copilotkit/runtime/langgraph";
import { NextRequest } from "next/server";

// Simple in-memory sliding-window rate limiter (per IP)
// Enable via RATE_LIMIT_ENABLED=true — off by default.
// For high-traffic deployments, consider Redis-backed rate limiting instead.
const RATE_LIMIT_ENABLED = process.env.RATE_LIMIT_ENABLED === "true";
const RATE_LIMIT_WINDOW_MS = Number(process.env.RATE_LIMIT_WINDOW_MS) || 60_000;
const RATE_LIMIT_MAX = Number(process.env.RATE_LIMIT_MAX) || 40;
const hits = new Map<string, number[]>();

function isRateLimited(ip: string): boolean {
  if (!RATE_LIMIT_ENABLED) return false;
  const now = Date.now();
  const timestamps = hits.get(ip)?.filter(t => t > now - RATE_LIMIT_WINDOW_MS) ?? [];
  timestamps.push(now);
  hits.set(ip, timestamps);
  return timestamps.length > RATE_LIMIT_MAX;
}

// Prune stale entries every 5 min to prevent unbounded memory growth
if (RATE_LIMIT_ENABLED) {
  setInterval(() => {
    const cutoff = Date.now() - RATE_LIMIT_WINDOW_MS;
    hits.forEach((timestamps, ip) => {
      const recent = timestamps.filter(t => t > cutoff);
      if (recent.length === 0) hits.delete(ip);
      else hits.set(ip, recent);
    });
  }, 300_000);
}

// Normalize Render's fromService hostport (bare host:port) into a full URL
const raw = process.env.LANGGRAPH_DEPLOYMENT_URL;
const deploymentUrl = !raw
  ? "http://localhost:8123"
  : raw.startsWith("http")
    ? raw
    : `http://${raw}`;

// 1. Define the agent connection to LangGraph
const defaultAgent = new LangGraphHttpAgent({
  url: deploymentUrl,
});

// 3. Define the route and CopilotRuntime for the agent
export const POST = async (req: NextRequest) => {
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ?? "unknown";
  if (isRateLimited(ip)) {
    return new Response("Too many requests", { status: 429 });
  }

  const { handleRequest } = copilotRuntimeNextJSAppRouterEndpoint({
    endpoint: "/api/copilotkit",
    serviceAdapter: new ExperimentalEmptyAdapter(),
    runtime: new CopilotRuntime({
      agents: { default: defaultAgent, },
      a2ui: { injectA2UITool: true },
      ...(process.env.MCP_SERVER_URL && {
        mcpApps: {
          servers: [{
            type: "http",
            url: process.env.MCP_SERVER_URL,
            serverId: "example_mcp_app",
          }],
        },
      }),
    }),
  });

  return handleRequest(req);
};



================================================
FILE: apps/app/src/app/api/health/route.ts
================================================
export function GET() {
  return Response.json({ status: "ok" });
}



================================================
FILE: apps/app/src/app/api/pick/route.ts
================================================
import { NextRequest, NextResponse } from "next/server";
import { getSession, setSession } from "./store";

/** GET — poll session status (desktop polls this) */
export async function GET(req: NextRequest) {
  const sessionId = req.nextUrl.searchParams.get("sessionId");
  if (!sessionId) return NextResponse.json({ error: "missing sessionId" }, { status: 400 });

  const session = getSession(sessionId);
  if (!session) return NextResponse.json({ status: "waiting" });

  // Consume the prompt on first read so duplicate polls don't re-trigger
  if (session.status === "picked" && session.prompt) {
    const prompt = session.prompt;
    setSession(sessionId, { status: "picked" });
    return NextResponse.json({ status: "picked", prompt });
  }

  return NextResponse.json(session);
}

/** PUT — mark session as scanned (mobile calls this on page load) */
export async function PUT(req: NextRequest) {
  const { sessionId } = await req.json();
  if (!sessionId) return NextResponse.json({ error: "missing sessionId" }, { status: 400 });

  const existing = getSession(sessionId);
  if (!existing || existing.status === "waiting") {
    setSession(sessionId, { status: "scanned" });
  }

  return NextResponse.json({ ok: true });
}

/** POST — submit picked prompt (mobile calls this when user picks an option) */
export async function POST(req: NextRequest) {
  const { sessionId, prompt } = await req.json();
  if (!sessionId || !prompt) {
    return NextResponse.json({ error: "missing sessionId or prompt" }, { status: 400 });
  }

  setSession(sessionId, { status: "picked", prompt });
  return NextResponse.json({ ok: true });
}



================================================
FILE: apps/app/src/app/api/pick/store.ts
================================================
/**
 * Simple in-memory session store for QR pick flow.
 * Shared across API route handlers via module-level state.
 */

export type PickSession = {
  status: "waiting" | "scanned" | "picked";
  prompt?: string;
};

const sessions = new Map<string, PickSession>();

// Auto-expire sessions after 10 minutes
const EXPIRY_MS = 10 * 60 * 1000;
const timers = new Map<string, ReturnType<typeof setTimeout>>();

export function getSession(sessionId: string): PickSession | undefined {
  return sessions.get(sessionId);
}

export function setSession(sessionId: string, data: PickSession) {
  sessions.set(sessionId, data);

  // Reset expiry timer
  const existing = timers.get(sessionId);
  if (existing) clearTimeout(existing);
  timers.set(
    sessionId,
    setTimeout(() => {
      sessions.delete(sessionId);
      timers.delete(sessionId);
    }, EXPIRY_MS),
  );
}



================================================
FILE: apps/app/src/app/api/pick/ip/route.ts
================================================
import { NextResponse } from "next/server";
import { networkInterfaces } from "os";

/** Returns the machine's LAN IPv4 address so phones on the same network can connect. */
export async function GET() {
  const nets = networkInterfaces();
  for (const name of Object.keys(nets)) {
    for (const net of nets[name] ?? []) {
      if (!net.internal && net.family === "IPv4") {
        return NextResponse.json({ ip: net.address });
      }
    }
  }
  return NextResponse.json({ ip: null });
}



================================================
FILE: apps/app/src/app/pick/page.tsx
================================================
"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";

/* ------------------------------------------------------------------ */
/*  Pool of visualization prompts — 3 are randomly selected per visit */
/* ------------------------------------------------------------------ */
const ALL_PROMPTS = [
  {
    emoji: "🌌",
    title: "Solar System",
    prompt: "Create an interactive 3D solar system with orbiting planets, realistic textures, and orbital paths. Include labels for each planet.",
  },
  {
    emoji: "🧬",
    title: "DNA Helix",
    prompt: "Visualize a rotating 3D DNA double helix with base pairs, phosphate backbone, and smooth animation. Color-code the nucleotide bases.",
  },
  {
    emoji: "📊",
    title: "Revenue Dashboard",
    prompt: "Build a revenue analytics dashboard with a bar chart showing monthly revenue, a pie chart for revenue by category, and KPI cards for total revenue, growth rate, and top category.",
  },
  {
    emoji: "🏗️",
    title: "Microservices Architecture",
    prompt: "Diagram a microservices architecture with an API gateway, auth service, user service, order service, notification service, and a message queue connecting them. Show the data flow.",
  },
  {
    emoji: "🌊",
    title: "Ocean Waves",
    prompt: "Create an interactive 3D ocean scene with realistic wave physics, dynamic lighting, and a sunset sky gradient. Add camera controls to explore the scene.",
  },
  {
    emoji: "🔮",
    title: "Neural Network",
    prompt: "Visualize a neural network with input, hidden, and output layers. Animate data flowing through the connections with glowing pulses. Show weights as line thickness.",
  },
  {
    emoji: "🗺️",
    title: "Force-Directed Graph",
    prompt: "Create a force-directed graph visualization showing a social network with 30 nodes and connections. Nodes should be draggable, color-coded by community, and sized by connection count.",
  },
  {
    emoji: "🎵",
    title: "Audio Visualizer",
    prompt: "Build a colorful audio frequency visualizer with animated bars that react to a simulated audio spectrum. Use a gradient color scheme and smooth animations.",
  },
  {
    emoji: "🏔️",
    title: "3D Terrain",
    prompt: "Generate a 3D terrain landscape with procedural heightmap, water plane, and atmospheric fog. Add orbit controls to explore the terrain from different angles.",
  },
  {
    emoji: "⚛️",
    title: "Atom Model",
    prompt: "Create an interactive 3D Bohr model of a carbon atom with orbiting electrons, nucleus with protons and neutrons, and orbital rings. Animate the electron paths.",
  },
  {
    emoji: "🌳",
    title: "Fractal Tree",
    prompt: "Visualize a recursive fractal tree that grows with animation. Add wind simulation that sways the branches. Use natural green-to-brown color gradients.",
  },
  {
    emoji: "🚀",
    title: "Rocket Launch",
    prompt: "Create a 3D animated rocket launch scene with exhaust particles, a launch pad, and a starfield background. Add camera tracking that follows the rocket.",
  },
];

function pickRandom<T>(arr: T[], n: number): T[] {
  const shuffled = [...arr].sort(() => Math.random() - 0.5);
  return shuffled.slice(0, n);
}

export default function PickPageWrapper() {
  return (
    <Suspense fallback={<div style={styles.container}><p style={{ color: "rgba(255,255,255,0.6)" }}>Loading...</p></div>}>
      <PickPage />
    </Suspense>
  );
}

function PickPage() {
  const searchParams = useSearchParams();
  const sessionId = searchParams.get("session");

  const [picked, setPicked] = useState(false);
  const [error, setError] = useState("");

  const options = useMemo(() => pickRandom(ALL_PROMPTS, 3), []);

  // Notify desktop that QR was scanned
  useEffect(() => {
    if (sessionId) {
      fetch("/api/pick", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sessionId }),
      }).catch(() => {});
    }
  }, [sessionId]);

  const handlePick = async (prompt: string) => {
    if (!sessionId || picked) return;
    setPicked(true);
    try {
      const res = await fetch("/api/pick", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sessionId, prompt }),
      });
      if (!res.ok) throw new Error("Failed to submit");
    } catch {
      setError("Something went wrong. Try again.");
      setPicked(false);
    }
  };

  if (!sessionId) {
    return (
      <div style={styles.container}>
        <p style={styles.errorText}>Invalid link — scan the QR code from the main app.</p>
      </div>
    );
  }

  if (picked) {
    return (
      <div style={styles.container}>
        <div style={styles.successCard}>
          <span style={{ fontSize: 48 }}>&#10003;</span>
          <h2 style={styles.successTitle}>Sent!</h2>
          <p style={styles.successSub}>Look up at the big screen to see it come to life.</p>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.container}>
      <h1 style={styles.heading}>Pick a Visualization</h1>
      <p style={styles.subheading}>Tap one and the AI agent will build it live.</p>

      <div style={styles.grid}>
        {options.map((opt) => (
          <button
            key={opt.title}
            onClick={() => handlePick(opt.prompt)}
            style={styles.card}
          >
            <span style={styles.emoji}>{opt.emoji}</span>
            <span style={styles.cardTitle}>{opt.title}</span>
          </button>
        ))}
      </div>

      {error && <p style={styles.errorText}>{error}</p>}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Inline styles — self-contained page, no dependency on app theme   */
/* ------------------------------------------------------------------ */
const styles: Record<string, React.CSSProperties> = {
  container: {
    minHeight: "100dvh",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    padding: "24px 16px",
    fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
    background: "linear-gradient(145deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%)",
    color: "#fff",
  },
  heading: {
    fontSize: 24,
    fontWeight: 700,
    margin: "0 0 4px",
    textAlign: "center" as const,
  },
  subheading: {
    fontSize: 14,
    color: "rgba(255,255,255,0.6)",
    margin: "0 0 32px",
    textAlign: "center" as const,
  },
  grid: {
    display: "flex",
    flexDirection: "column" as const,
    gap: 14,
    width: "100%",
    maxWidth: 340,
  },
  card: {
    display: "flex",
    alignItems: "center",
    gap: 14,
    padding: "18px 20px",
    borderRadius: 16,
    border: "1px solid rgba(255,255,255,0.12)",
    background: "rgba(255,255,255,0.06)",
    backdropFilter: "blur(12px)",
    color: "#fff",
    fontSize: 16,
    fontWeight: 600,
    cursor: "pointer",
    transition: "transform 0.15s, background 0.15s",
    WebkitTapHighlightColor: "transparent",
    textAlign: "left" as const,
    fontFamily: "inherit",
  },
  emoji: {
    fontSize: 28,
    lineHeight: 1,
  },
  cardTitle: {
    flex: 1,
  },
  errorText: {
    color: "#ff6b6b",
    fontSize: 14,
    marginTop: 16,
    textAlign: "center" as const,
  },
  successCard: {
    display: "flex",
    flexDirection: "column" as const,
    alignItems: "center",
    gap: 8,
    color: "#85e0ce",
  },
  successTitle: {
    fontSize: 24,
    fontWeight: 700,
    margin: 0,
  },
  successSub: {
    fontSize: 14,
    color: "rgba(255,255,255,0.6)",
    margin: 0,
    textAlign: "center" as const,
  },
};



================================================
FILE: apps/app/src/components/desktop-tip-modal.tsx
================================================
"use client";

import { useEffect, useSyncExternalStore } from "react";

const DISMISSED_KEY = "desktop-tip-dismissed";

let listeners: Array<() => void> = [];
function emitChange() {
  listeners.forEach((l) => l());
}

export function DesktopTipModal() {
  const notDismissed = useSyncExternalStore(
    (listener) => {
      listeners.push(listener);
      return () => {
        listeners = listeners.filter((l) => l !== listener);
      };
    },
    () => {
      try { return !sessionStorage.getItem(DISMISSED_KEY); }
      catch { return false; }
    },
    () => false,
  );

  const dismiss = () => {
    try { sessionStorage.setItem(DISMISSED_KEY, "1"); }
    catch { /* privacy-restricted context */ }
    emitChange();
  };

  useEffect(() => {
    if (!notDismissed) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") dismiss();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  });

  if (!notDismissed) return null;

  return (
    <div
      onClick={dismiss}
      className="fixed inset-0 z-[9999] flex items-center justify-center p-6 sm:hidden"
      style={{
        background: "rgba(0,0,0,0.45)",
        backdropFilter: "blur(6px)",
        WebkitBackdropFilter: "blur(6px)",
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          background: "var(--color-glass-dark, rgba(255,255,255,0.9))",
          backdropFilter: "blur(16px)",
          WebkitBackdropFilter: "blur(16px)",
          border: "1px solid var(--color-border-glass, rgba(255,255,255,0.3))",
          borderRadius: "var(--radius-xl, 16px)",
          boxShadow: "var(--shadow-glass, 0 4px 30px rgba(0,0,0,0.1))",
          padding: "32px 28px",
          maxWidth: 340,
          width: "100%",
          textAlign: "center",
          fontFamily: "var(--font-family)",
        }}
      >
        {/* Monitor icon */}
        <div
          style={{
            width: 56,
            height: 56,
            margin: "0 auto 20px",
            borderRadius: 14,
            background: "linear-gradient(135deg, rgba(190,194,255,0.15), rgba(133,224,206,0.12))",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <svg
            width="28"
            height="28"
            viewBox="0 0 24 24"
            fill="none"
            stroke="var(--color-lilac-dark, #9599CC)"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <rect x="2" y="3" width="20" height="14" rx="2" />
            <path d="M8 21h8" />
            <path d="M12 17v4" />
          </svg>
        </div>

        <h2
          style={{
            fontSize: 18,
            fontWeight: 700,
            color: "var(--text-primary, #374151)",
            margin: "0 0 8px",
            letterSpacing: "-0.01em",
          }}
        >
          Best viewed on desktop
        </h2>

        <p
          style={{
            fontSize: 14,
            color: "var(--text-secondary, #6b7280)",
            margin: "0 0 24px",
            lineHeight: 1.5,
          }}
        >
          This experience includes interactive visualizations that work best on larger screens.
        </p>

        <button
          onClick={dismiss}
          style={{
            width: "100%",
            padding: "10px 20px",
            borderRadius: 999,
            fontSize: 14,
            fontWeight: 600,
            fontFamily: "var(--font-family)",
            color: "#fff",
            background: "linear-gradient(135deg, var(--color-lilac-dark, #9599CC), var(--color-mint-dark, #1B936F))",
            border: "none",
            boxShadow: "0 1px 4px rgba(149,153,204,0.3)",
            cursor: "pointer",
          }}
        >
          Continue anyway
        </button>
      </div>
    </div>
  );
}



================================================
FILE: apps/app/src/components/explainer-cards.tsx
================================================
"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

const cards = [
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21.21 15.89A10 10 0 1 1 8 2.83" />
        <path d="M22 12A10 10 0 0 0 12 2v10z" />
      </svg>
    ),
    title: "Generative UI",
    description:
      "AI generates interactive charts, visualizations, and rich components directly in the conversation.",
  },
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="2" y="3" width="20" height="14" rx="2" ry="2" />
        <line x1="8" y1="21" x2="16" y2="21" />
        <line x1="12" y1="17" x2="12" y2="21" />
      </svg>
    ),
    title: "Interactive Widgets",
    description:
      "Complex HTML/JS visualizations run in sandboxed iframes — try asking for an animation or diagram.",
  },
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <polygon points="12 2 2 7 12 12 22 7 12 2" />
        <polyline points="2 17 12 22 22 17" />
        <polyline points="2 12 12 17 22 12" />
      </svg>
    ),
    title: "Visualize Anything",
    description:
      "Ask for algorithm visualizations, 3D animations, diagrams, or any interactive visual explanation.",
  },
];

function ExplainerCards() {
  return (
    <div className="explainer-cards">
      {cards.map((card) => (
        <div key={card.title} className="explainer-card">
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <div className="explainer-card-icon">
              {card.icon}
            </div>
            <span
              style={{
                fontSize: "13px",
                fontWeight: 600,
                color: "var(--text-primary)",
              }}
            >
              {card.title}
            </span>
          </div>
          <p
            style={{
              fontSize: "12px",
              lineHeight: 1.5,
              color: "var(--text-secondary)",
              margin: 0,
            }}
          >
            {card.description}
          </p>
        </div>
      ))}
    </div>
  );
}

/**
 * Portal that injects ExplainerCards into the CopilotKit welcome screen.
 * Inserts a wrapper div inside the welcome screen's main content area,
 * positioned before the suggestion pills. Auto-removes when the welcome
 * screen disappears (user sends a message).
 */
export function ExplainerCardsPortal() {
  const [portalTarget, setPortalTarget] = useState<HTMLElement | null>(null);

  useEffect(() => {
    const WELCOME_SELECTOR = '[data-testid="copilot-welcome-screen"]';
    const PORTAL_ID = "explainer-cards-portal";

    const tryAttach = () => {
      const welcomeScreen = document.querySelector<HTMLElement>(WELCOME_SELECTOR);
      if (!welcomeScreen) {
        setPortalTarget(null);
        return;
      }

      // Reuse existing portal container if present
      let portal = document.getElementById(PORTAL_ID);
      if (portal) {
        setPortalTarget(portal);
        return;
      }

      // Insert portal container inside the welcome screen's main content div,
      // before the suggestions row
      const mainContent = welcomeScreen.children[0] as HTMLElement | undefined;
      if (!mainContent) return;

      portal = document.createElement("div");
      portal.id = PORTAL_ID;
      portal.style.width = "100%";

      // Insert before the last child (suggestions row)
      const suggestionsRow = mainContent.lastElementChild;
      if (suggestionsRow) {
        mainContent.insertBefore(portal, suggestionsRow);
      } else {
        mainContent.appendChild(portal);
      }

      setPortalTarget(portal);
    };

    tryAttach();

    const observer = new MutationObserver(() => {
      const welcomeScreen = document.querySelector<HTMLElement>(WELCOME_SELECTOR);
      if (!welcomeScreen) {
        // Welcome screen removed (chat started) — clean up
        const stale = document.getElementById(PORTAL_ID);
        if (stale) stale.remove();
        setPortalTarget(null);
      } else if (!document.getElementById(PORTAL_ID)) {
        // Welcome screen appeared but no portal yet
        tryAttach();
      }
    });

    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, []);

  if (!portalTarget) return null;

  return createPortal(<ExplainerCards />, portalTarget);
}



================================================
FILE: apps/app/src/components/tool-rendering.tsx
================================================
"use client";

import { useEffect, useRef } from "react";

interface ToolReasoningProps {
  name: string;
  args?: object | unknown;
  status: string;
}

const statusIndicator = {
  executing: <span className="inline-block h-3 w-3 rounded-full border-2 border-gray-400 border-t-transparent animate-spin" />,
  inProgress: <span className="inline-block h-3 w-3 rounded-full border-2 border-gray-400 border-t-transparent animate-spin" />,
  complete: <span className="text-green-500 text-xs">✓</span>,
};

function formatValue(value: unknown): string {
  if (Array.isArray(value)) return `[${value.length} items]`;
  if (typeof value === "object" && value !== null)
    return `{${Object.keys(value).length} keys}`;
  if (typeof value === "string") return `"${value}"`;
  return String(value);
}

export function ToolReasoning({ name, args, status }: ToolReasoningProps) {
  const entries = args ? Object.entries(args) : [];
  const detailsRef = useRef<HTMLDetailsElement>(null);
  const toolStatus = status as "complete" | "inProgress" | "executing"

  // Auto-open while executing, auto-close when complete
  useEffect(() => {
    if (!detailsRef.current) return;
    detailsRef.current.open = status === "executing";
  }, [status]);

  return (
    <div className="my-2 text-sm">
      {entries.length > 0 ? (
        <details ref={detailsRef} open>
          <summary className="flex items-center gap-2 text-gray-600 dark:text-gray-400 cursor-pointer list-none">
            {statusIndicator[toolStatus]}
            <span className="font-medium">{name}</span>
            <span className="text-[10px]">▼</span>
          </summary>
          <div className="pl-5 mt-1 space-y-1 text-xs text-gray-500 dark:text-zinc-400">
            {entries.map(([key, value]) => (
              <div key={key} className="flex gap-2 min-w-0">
                <span className="font-medium shrink-0">{key}:</span>
                <span className="text-gray-600 dark:text-gray-400 truncate">
                  {formatValue(value)}
                </span>
              </div>
            ))}
          </div>
        </details>
      ) : (
        <div className="flex items-center gap-2 text-gray-600 dark:text-gray-400">
          {statusIndicator[toolStatus]}
          <span className="font-medium">{name}</span>
        </div>
      )}
    </div>
  );
}



================================================
FILE: apps/app/src/components/demo-gallery/category-filter.tsx
================================================
"use client";

import type { DemoCategory } from "./demo-data";
import { DEMO_CATEGORIES } from "./demo-data";

interface CategoryFilterProps {
  selected: DemoCategory | null;
  onSelect: (category: DemoCategory | null) => void;
}

export function CategoryFilter({ selected, onSelect }: CategoryFilterProps) {
  const categories: (DemoCategory | null)[] = [null, ...DEMO_CATEGORIES];

  return (
    <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-none">
      {categories.map((cat) => {
        const isActive = cat === selected;
        return (
          <button
            key={cat ?? "all"}
            onClick={() => onSelect(cat)}
            className="demo-gallery-chip shrink-0 px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-150 cursor-pointer"
            style={{
              background: isActive
                ? "linear-gradient(135deg, var(--color-lilac-dark, #6366f1), var(--color-mint-dark, #10b981))"
                : "var(--surface-primary, rgba(255,255,255,0.6))",
              color: isActive ? "#fff" : "var(--text-secondary, #666)",
              border: isActive
                ? "none"
                : "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
            }}
          >
            {cat ?? "All"}
          </button>
        );
      })}
    </div>
  );
}



================================================
FILE: apps/app/src/components/demo-gallery/demo-card.tsx
================================================
"use client";

import type { DemoItem } from "./demo-data";

const CATEGORY_COLORS: Record<string, { bg: string; text: string }> = {
  "3D / Animation": { bg: "rgba(139,92,246,0.12)", text: "rgba(139,92,246,1)" },
  "Data Visualization": { bg: "rgba(59,130,246,0.12)", text: "rgba(59,130,246,1)" },
  Diagrams: { bg: "rgba(16,185,129,0.12)", text: "rgba(16,185,129,1)" },
  Interactive: { bg: "rgba(245,158,11,0.12)", text: "rgba(245,158,11,1)" },
  "UI Components": { bg: "rgba(236,72,153,0.12)", text: "rgba(236,72,153,1)" },
};

interface DemoCardProps {
  demo: DemoItem;
  onTry: (demo: DemoItem) => void;
}

export function DemoCard({ demo, onTry }: DemoCardProps) {
  const categoryColor = CATEGORY_COLORS[demo.category] ?? {
    bg: "rgba(100,100,100,0.12)",
    text: "rgba(100,100,100,1)",
  };

  return (
    <button
      onClick={() => onTry(demo)}
      className="demo-gallery-card rounded-xl overflow-hidden flex flex-col text-left transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 cursor-pointer w-full"
      style={{
        border: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
        background: "var(--surface-primary, #fff)",
      }}
    >
      <div className="flex flex-col gap-1.5 p-4 flex-1">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg">{demo.emoji}</span>
            <h3
              className="text-sm font-semibold truncate"
              style={{ color: "var(--text-primary, #1a1a1a)" }}
            >
              {demo.title}
            </h3>
          </div>
          <span
            className="text-[10px] font-semibold px-2 py-0.5 rounded-full shrink-0"
            style={{
              background: categoryColor.bg,
              color: categoryColor.text,
            }}
          >
            {demo.category}
          </span>
        </div>
        <p
          className="text-xs line-clamp-2"
          style={{ color: "var(--text-secondary, #666)" }}
        >
          {demo.description}
        </p>
      </div>
    </button>
  );
}



================================================
FILE: apps/app/src/components/demo-gallery/demo-data.ts
================================================
export type DemoCategory =
  | "3D / Animation"
  | "Data Visualization"
  | "Diagrams"
  | "Interactive"
  | "UI Components";

export interface DemoItem {
  id: string;
  title: string;
  description: string;
  category: DemoCategory;
  emoji: string;
  prompt: string;
}

export const DEMO_EXAMPLES: DemoItem[] = [
  {
    id: "demo-pitch-roll-yaw",
    title: "Pitch, Roll & Yaw",
    description:
      "Interactive 3D airplane explaining pitch, roll, and yaw with control buttons",
    category: "3D / Animation",
    emoji: "✈️",
    prompt:
      "Create a 3D plane in Three.js to explain how pitch, roll, and yaw work. Give me buttons to control each axis. Add labels showing which rotation is which.",
  },
  {
    id: "demo-weather",
    title: "Weather Card",
    description:
      "Current weather conditions with temperature, humidity, wind, and UV index",
    category: "UI Components",
    emoji: "🌤️",
    prompt:
      "Create a beautiful weather card showing current conditions for San Francisco with temperature, humidity, wind speed, UV index, and a 5-day mini forecast.",
  },
  {
    id: "demo-binary-search",
    title: "Binary Search",
    description:
      "Step-by-step visualization of binary search on a sorted array",
    category: "Diagrams",
    emoji: "🔍",
    prompt:
      "Visualize how binary search works on a sorted list. Step by step with animation. Show the high, low, and mid pointers moving.",
  },
  {
    id: "demo-solar-system",
    title: "Solar System",
    description:
      "3D solar system with orbiting planets you can click for facts",
    category: "3D / Animation",
    emoji: "🪐",
    prompt:
      "Build a 3D solar system with orbiting planets using Three.js. Let me click on each planet to see facts about it. Include realistic relative sizes and orbital speeds.",
  },
  {
    id: "demo-dashboard",
    title: "KPI Dashboard",
    description:
      "Quarterly performance dashboard with metrics cards and bar chart",
    category: "Data Visualization",
    emoji: "📊",
    prompt:
      "Create a KPI dashboard showing Q1 2026 performance with revenue, active users, and conversion rate. Include a monthly revenue bar chart and trend indicators.",
  },
  {
    id: "demo-sorting",
    title: "Sorting Comparison",
    description:
      "Animated side-by-side comparison of bubble sort vs quicksort",
    category: "Diagrams",
    emoji: "📶",
    prompt:
      "Create an animated comparison of bubble sort vs quicksort running side by side on the same random array. Add speed controls and a step counter.",
  },
  {
    id: "demo-pomodoro",
    title: "Pomodoro Timer",
    description:
      "Focus timer with circular progress ring, session counter, and controls",
    category: "Interactive",
    emoji: "🍅",
    prompt:
      "Build a Pomodoro timer with a circular progress ring, start/pause/reset buttons, and a session counter. Use 25 min work / 5 min break intervals. Make it look clean and minimal.",
  },
  {
    id: "demo-neural-network",
    title: "Neural Network",
    description:
      "Interactive neural network diagram with animated forward pass",
    category: "Diagrams",
    emoji: "🧠",
    prompt:
      "Visualize a simple neural network with input, hidden, and output layers. Animate the forward pass showing data flowing through the network. Let me adjust the number of neurons per layer.",
  },
  {
    id: "demo-invoice",
    title: "Invoice Card",
    description:
      "Compact invoice card with amount, client info, and action buttons",
    category: "UI Components",
    emoji: "🧾",
    prompt:
      "Create an invoice card showing a monthly billing summary with client name, amount due, invoice number, and send/expand action buttons.",
  },
  {
    id: "demo-music-visualizer",
    title: "Music Equalizer",
    description:
      "Audio equalizer visualization with animated frequency bars and controls",
    category: "3D / Animation",
    emoji: "🎵",
    prompt:
      "Create a music equalizer visualization with animated bars that respond to frequency sliders. Add controls for bass, mid, and treble. Use a gradient color scheme.",
  },
];

export const DEMO_CATEGORIES: DemoCategory[] = [
  "3D / Animation",
  "Data Visualization",
  "Diagrams",
  "Interactive",
  "UI Components",
];



================================================
FILE: apps/app/src/components/demo-gallery/grid-icon.tsx
================================================
import type { CSSProperties } from "react";

interface GridIconProps {
  size?: number;
  style?: CSSProperties;
}

export function GridIcon({ size = 18, style }: GridIconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      style={style}
    >
      <rect width="7" height="7" x="3" y="3" rx="1" />
      <rect width="7" height="7" x="14" y="3" rx="1" />
      <rect width="7" height="7" x="14" y="14" rx="1" />
      <rect width="7" height="7" x="3" y="14" rx="1" />
    </svg>
  );
}



================================================
FILE: apps/app/src/components/demo-gallery/index.tsx
================================================
"use client";

import { useState, useEffect } from "react";
import { DEMO_EXAMPLES, type DemoCategory, type DemoItem } from "./demo-data";
import { DemoCard } from "./demo-card";
import { CategoryFilter } from "./category-filter";
import { GridIcon } from "./grid-icon";

export type { DemoItem } from "./demo-data";

interface DemoGalleryProps {
  open: boolean;
  onClose: () => void;
  onTryDemo: (demo: DemoItem) => void;
}

export function DemoGallery({ open, onClose, onTryDemo }: DemoGalleryProps) {
  const [selectedCategory, setSelectedCategory] =
    useState<DemoCategory | null>(null);

  const filtered = selectedCategory
    ? DEMO_EXAMPLES.filter((d) => d.category === selectedCategory)
    : DEMO_EXAMPLES;

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  return (
    <>
      {/* Backdrop */}
      {open && (
        <div
          className="fixed inset-0 z-40"
          style={{ background: "rgba(0,0,0,0.3)", backdropFilter: "blur(2px)" }}
          onClick={onClose}
        />
      )}

      {/* Drawer: full-screen bottom sheet on mobile, right side panel on sm+ */}
      <div
        className={`demo-gallery-drawer fixed z-50 flex flex-col transition-transform duration-300 ease-in-out ${open ? "demo-gallery-drawer--open" : ""}`}
        style={{ background: "var(--surface-primary, #fff)" }}
      >
        {/* Header */}
        <div
          className="flex items-center justify-between px-4 sm:px-5 py-3 sm:py-4 shrink-0"
          style={{
            borderBottom:
              "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
          }}
        >
          <div className="flex items-center gap-2">
            <GridIcon size={18} style={{ color: "var(--text-secondary, #666)" }} />
            <h2
              className="text-base font-semibold"
              style={{ color: "var(--text-primary, #1a1a1a)" }}
            >
              Demo Gallery
            </h2>
            <span
              className="text-xs font-medium px-2 py-0.5 rounded-full"
              style={{
                background: "var(--color-background-secondary, #f5f5f5)",
                color: "var(--text-secondary, #666)",
              }}
            >
              {DEMO_EXAMPLES.length}
            </span>
          </div>
          <button
            onClick={onClose}
            className="p-2 -mr-1 rounded-lg transition-colors duration-150 cursor-pointer"
            style={{ color: "var(--text-secondary, #666)" }}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
        </div>

        {/* Category filter */}
        <div className="px-4 sm:px-5 pt-3 sm:pt-4 pb-2 shrink-0">
          <CategoryFilter
            selected={selectedCategory}
            onSelect={setSelectedCategory}
          />
        </div>

        {/* Card list */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-5 pb-5 overscroll-contain">
          <div className="flex flex-col gap-3 pt-2">
            {filtered.map((demo) => (
              <DemoCard key={demo.id} demo={demo} onTry={onTryDemo} />
            ))}
          </div>

          {filtered.length === 0 && (
            <div className="flex flex-col items-center justify-center py-16 gap-2">
              <p
                className="text-sm font-medium"
                style={{ color: "var(--text-secondary, #666)" }}
              >
                No demos in this category
              </p>
            </div>
          )}
        </div>
      </div>
    </>
  );
}



================================================
FILE: apps/app/src/components/example-layout/index.tsx
================================================
"use client";

import { ReactNode } from "react";

interface ExampleLayoutProps {
  chatContent: ReactNode;
}

export function ExampleLayout({
  chatContent,
}: ExampleLayoutProps) {
  return (
    <div className="flex-1 min-h-0 flex flex-row">
      {/* Chat Content */}
      <div className="h-full flex-1 max-lg:px-4">
        {chatContent}
      </div>
    </div>
  );
}



================================================
FILE: apps/app/src/components/generative-ui/export-overlay.tsx
================================================
"use client";

import { useState, useCallback, useMemo, useRef, useEffect, type ReactNode } from "react";
import {
  assembleStandaloneHtml,
  chartToStandaloneHtml,
  triggerDownload,
  slugify,
} from "./export-utils";

interface ExportOverlayProps {
  title: string;
  html?: string;
  componentData?: Record<string, unknown>;
  componentType: string;
  ready?: boolean;
  children: ReactNode;
}

export function ExportOverlay({
  title,
  html,
  componentData,
  componentType,
  ready = true,
  children,
}: ExportOverlayProps) {
  const [copyState, setCopyState] = useState<"idle" | "copied">("idle");
  const [menuOpen, setMenuOpen] = useState(false);
  const [hovered, setHovered] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close menu on outside click
  useEffect(() => {
    if (!menuOpen) return;
    const handleClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [menuOpen]);

  const exportHtml = useMemo(() => {
    if (componentType === "widgetRenderer" && html) {
      return assembleStandaloneHtml(html, title);
    }
    if ((componentType === "barChart" || componentType === "pieChart") && componentData) {
      const chartType = componentType === "barChart" ? "bar" : "pie";
      return chartToStandaloneHtml(
        chartType,
        componentData as { title: string; description: string; data: Array<{ label: string; value: number }> }
      );
    }
    return null;
  }, [componentType, html, componentData, title]);

  const handleDownload = useCallback(() => {
    if (!exportHtml) return;
    const filename = `${slugify(title) || "visualization"}.html`;
    triggerDownload(exportHtml, filename);
    setMenuOpen(false);
  }, [exportHtml, title]);

  const handleCopy = useCallback(() => {
    const textToCopy = componentType === "widgetRenderer" ? html : exportHtml;
    if (!textToCopy) return;
    navigator.clipboard.writeText(textToCopy).then(
      () => {
        setCopyState("copied");
        setMenuOpen(false);
        setTimeout(() => setCopyState("idle"), 1800);
      },
      () => {
        // Clipboard write failed (e.g. permission denied, iframe context)
        setMenuOpen(false);
      }
    );
  }, [componentType, html, exportHtml]);

  const showTrigger = ready && exportHtml && (hovered || menuOpen);

  return (
    <div
      className="relative"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <div
        className="absolute top-2 right-2 z-10 transition-opacity duration-200"
        style={{
          opacity: showTrigger ? 1 : 0,
          pointerEvents: showTrigger ? "auto" : "none",
        }}
      >
        <div ref={menuRef} className="relative">
          <button
            onClick={() => setMenuOpen((v) => !v)}
            className="flex items-center justify-center rounded-lg p-1.5 shadow-md transition-all duration-150 hover:scale-105"
            style={{
              background: "var(--surface-primary, #fff)",
              border: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
              color: "var(--text-secondary, #666)",
            }}
            title="Options"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <circle cx="5" cy="12" r="1.5" />
              <circle cx="12" cy="12" r="1.5" />
              <circle cx="19" cy="12" r="1.5" />
            </svg>
          </button>

          {menuOpen && (
            <div
              className="absolute top-full right-0 mt-1 rounded-lg py-1 shadow-lg min-w-[180px]"
              style={{
                background: "var(--surface-primary, #fff)",
                border: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
                animation: "tmpl-slideIn 0.15s ease-out",
              }}
            >
              <button
                onClick={handleCopy}
                className="flex items-center gap-2.5 w-full px-3 py-2 text-xs text-left transition-colors duration-100"
                style={{ color: copyState === "copied" ? "var(--color-text-success, #3B6D11)" : "var(--text-primary, #1a1a1a)" }}
                onMouseEnter={(e) => (e.currentTarget.style.background = "var(--color-background-secondary, #f5f5f5)")}
                onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
              >
                {copyState === "copied" ? (
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M20 6 9 17l-5-5" />
                  </svg>
                ) : (
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                  </svg>
                )}
                {copyState === "copied" ? "Copied!" : "Copy to clipboard"}
              </button>
              <button
                onClick={handleDownload}
                className="flex items-center gap-2.5 w-full px-3 py-2 text-xs text-left transition-colors duration-100"
                style={{ color: "var(--text-primary, #1a1a1a)" }}
                onMouseEnter={(e) => (e.currentTarget.style.background = "var(--color-background-secondary, #f5f5f5)")}
                onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="7 10 12 15 17 10" />
                  <line x1="12" y1="15" x2="12" y2="3" />
                </svg>
                Download file
              </button>
            </div>
          )}
        </div>
      </div>

      {children}
    </div>
  );
}



================================================
FILE: apps/app/src/components/generative-ui/export-utils.ts
================================================
import { THEME_CSS, SVG_CLASSES_CSS, FORM_STYLES_CSS } from "./widget-renderer";

const CHART_COLORS = [
  "#3b82f6",
  "#8b5cf6",
  "#ec4899",
  "#f59e0b",
  "#10b981",
  "#06b6d4",
  "#f97316",
];

// Import map matching widget-renderer's assembleShell — allows widgets that
// use bare specifiers (e.g. `import * as THREE from "three"`) to work standalone.
const IMPORT_MAP = `<script type="importmap">
  {
    "imports": {
      "three": "https://esm.sh/three",
      "three/": "https://esm.sh/three/",
      "gsap": "https://esm.sh/gsap",
      "gsap/": "https://esm.sh/gsap/",
      "d3": "https://esm.sh/d3",
      "d3/": "https://esm.sh/d3/",
      "chart.js": "https://esm.sh/chart.js",
      "chart.js/": "https://esm.sh/chart.js/"
    }
  }
  </script>`;

/**
 * Wrap a raw HTML fragment (the same string passed to WidgetRenderer)
 * in a standalone document that works when opened in a browser.
 */
export function assembleStandaloneHtml(html: string, title: string): string {
  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  ${IMPORT_MAP}
  <style>
    ${THEME_CSS}
    ${SVG_CLASSES_CSS}
    ${FORM_STYLES_CSS}
  </style>
</head>
<body>
  <div id="content">
    ${html}
  </div>
  <script>
    // Stub bridge functions so onclick="sendPrompt(...)" doesn't throw
    window.sendPrompt = function() {};
    window.openLink = function(url) { if (url) window.open(url, '_blank'); };
    document.addEventListener('click', function(e) {
      var a = e.target.closest('a[href]');
      if (a && a.href.startsWith('http')) {
        e.preventDefault();
        window.open(a.href, '_blank');
      }
    });
  </script>
</body>
</html>`;
}

/**
 * Generate a standalone HTML file that renders a chart using Chart.js from CDN.
 */
export function chartToStandaloneHtml(
  type: "bar" | "pie",
  data: { title: string; description: string; data: Array<{ label: string; value: number }> }
): string {
  const labels = JSON.stringify(data.data.map((d) => d.label));
  const values = JSON.stringify(data.data.map((d) => d.value));
  const colors = JSON.stringify(
    data.data.map((_, i) => CHART_COLORS[i % CHART_COLORS.length])
  );

  const chartConfig =
    type === "bar"
      ? `{
        type: 'bar',
        data: {
          labels: ${labels},
          datasets: [{
            data: ${values},
            backgroundColor: ${colors},
            borderRadius: 4,
          }]
        },
        options: {
          responsive: true,
          plugins: {
            legend: { display: false },
            tooltip: { backgroundColor: '#1f2937', titleColor: '#fff', bodyColor: '#fff', cornerRadius: 8, padding: 10 }
          },
          scales: {
            x: { grid: { display: false } },
            y: { grid: { color: 'rgba(0,0,0,0.06)' } }
          }
        }
      }`
      : `{
        type: 'pie',
        data: {
          labels: ${labels},
          datasets: [{
            data: ${values},
            backgroundColor: ${colors},
          }]
        },
        options: {
          responsive: true,
          plugins: {
            legend: { position: 'bottom', labels: { padding: 16, usePointStyle: true } },
            tooltip: { backgroundColor: '#1f2937', titleColor: '#fff', bodyColor: '#fff', cornerRadius: 8, padding: 10 }
          }
        }
      }`;

  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(data.title)}</title>
  <style>
    ${THEME_CSS}
    body { font-family: system-ui, -apple-system, sans-serif; padding: 24px; max-width: 640px; margin: 0 auto; }
    h3 { font-size: 20px; font-weight: 700; margin: 0 0 4px; color: var(--color-text-primary); }
    p { font-size: 14px; color: var(--color-text-secondary); margin: 0 0 20px; }
    canvas { max-height: 360px; }
  </style>
</head>
<body>
  <h3>${escapeHtml(data.title)}</h3>
  <p>${escapeHtml(data.description)}</p>
  <canvas id="chart"></canvas>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js"></script>
  <script>
    new Chart(document.getElementById('chart'), ${chartConfig});
  </script>
</body>
</html>`;
}

export function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export function triggerDownload(htmlString: string, filename: string): void {
  const blob = new Blob([htmlString], { type: "text/html" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}



================================================
FILE: apps/app/src/components/generative-ui/idiomorph-inline.ts
================================================
// idiomorph v0.3.0 — https://github.com/bigskysoftware/idiomorph
// Minified source inlined for use inside sandboxed iframes (no network access).
//
// To update:
//   1. npm install idiomorph@<version>  (or download from GitHub releases)
//   2. Copy the minified IIFE build into the IDIOMORPH_JS string below
//   3. Update the version comment above
//   4. Verify: the global `Idiomorph.morph(target, newContent, opts)` must be available
//
// Do NOT edit the minified code by hand.

export const IDIOMORPH_JS = `var Idiomorph=function(){"use strict";let o=new Set;let n={morphStyle:"outerHTML",callbacks:{beforeNodeAdded:t,afterNodeAdded:t,beforeNodeMorphed:t,afterNodeMorphed:t,beforeNodeRemoved:t,afterNodeRemoved:t,beforeAttributeUpdated:t},head:{style:"merge",shouldPreserve:function(e){return e.getAttribute("im-preserve")==="true"},shouldReAppend:function(e){return e.getAttribute("im-re-append")==="true"},shouldRemove:t,afterHeadMorphed:t}};function e(e,t,n={}){if(e instanceof Document){e=e.documentElement}if(typeof t==="string"){t=k(t)}let l=y(t);let r=p(e,l,n);return a(e,l,r)}function a(r,i,o){if(o.head.block){let t=r.querySelector("head");let n=i.querySelector("head");if(t&&n){let e=c(n,t,o);Promise.all(e).then(function(){a(r,i,Object.assign(o,{head:{block:false,ignore:true}}))});return}}if(o.morphStyle==="innerHTML"){l(i,r,o);return r.children}else if(o.morphStyle==="outerHTML"||o.morphStyle==null){let e=M(i,r,o);let t=e?.previousSibling;let n=e?.nextSibling;let l=d(r,e,o);if(e){return N(t,l,n)}else{return[]}}else{throw"Do not understand how to morph style "+o.morphStyle}}function u(e,t){return t.ignoreActiveValue&&e===document.activeElement}function d(e,t,n){if(n.ignoreActive&&e===document.activeElement){}else if(t==null){if(n.callbacks.beforeNodeRemoved(e)===false)return e;e.remove();n.callbacks.afterNodeRemoved(e);return null}else if(!g(e,t)){if(n.callbacks.beforeNodeRemoved(e)===false)return e;if(n.callbacks.beforeNodeAdded(t)===false)return e;e.parentElement.replaceChild(t,e);n.callbacks.afterNodeAdded(t);n.callbacks.afterNodeRemoved(e);return t}else{if(n.callbacks.beforeNodeMorphed(e,t)===false)return e;if(e instanceof HTMLHeadElement&&n.head.ignore){}else if(e instanceof HTMLHeadElement&&n.head.style!=="morph"){c(t,e,n)}else{r(t,e,n);if(!u(e,n)){l(t,e,n)}}n.callbacks.afterNodeMorphed(e,t);return e}}function l(n,l,r){let i=n.firstChild;let o=l.firstChild;let a;while(i){a=i;i=a.nextSibling;if(o==null){if(r.callbacks.beforeNodeAdded(a)===false)return;l.appendChild(a);r.callbacks.afterNodeAdded(a);H(r,a);continue}if(b(a,o,r)){d(o,a,r);o=o.nextSibling;H(r,a);continue}let e=A(n,l,a,o,r);if(e){o=v(o,e,r);d(e,a,r);H(r,a);continue}let t=S(n,l,a,o,r);if(t){o=v(o,t,r);d(t,a,r);H(r,a);continue}if(r.callbacks.beforeNodeAdded(a)===false)return;l.insertBefore(a,o);r.callbacks.afterNodeAdded(a);H(r,a)}while(o!==null){let e=o;o=o.nextSibling;T(e,r)}}function f(e,t,n,l){if(e==="value"&&l.ignoreActiveValue&&t===document.activeElement){return true}return l.callbacks.beforeAttributeUpdated(e,t,n)===false}function r(t,n,l){let e=t.nodeType;if(e===1){const r=t.attributes;const i=n.attributes;for(const o of r){if(f(o.name,n,"update",l)){continue}if(n.getAttribute(o.name)!==o.value){n.setAttribute(o.name,o.value)}}for(let e=i.length-1;0<=e;e--){const a=i[e];if(f(a.name,n,"remove",l)){continue}if(!t.hasAttribute(a.name)){n.removeAttribute(a.name)}}}if(e===8||e===3){if(n.nodeValue!==t.nodeValue){n.nodeValue=t.nodeValue}}if(!u(n,l)){s(t,n,l)}}function i(t,n,l,r){if(t[l]!==n[l]){let e=f(l,n,"update",r);if(!e){n[l]=t[l]}if(t[l]){if(!e){n.setAttribute(l,t[l])}}else{if(!f(l,n,"remove",r)){n.removeAttribute(l)}}}}function s(n,l,r){if(n instanceof HTMLInputElement&&l instanceof HTMLInputElement&&n.type!=="file"){let e=n.value;let t=l.value;i(n,l,"checked",r);i(n,l,"disabled",r);if(!n.hasAttribute("value")){if(!f("value",l,"remove",r)){l.value="";l.removeAttribute("value")}}else if(e!==t){if(!f("value",l,"update",r)){l.setAttribute("value",e);l.value=e}}}else if(n instanceof HTMLOptionElement){i(n,l,"selected",r)}else if(n instanceof HTMLTextAreaElement&&l instanceof HTMLTextAreaElement){let e=n.value;let t=l.value;if(f("value",l,"update",r)){return}if(e!==t){l.value=e}if(l.firstChild&&l.firstChild.nodeValue!==e){l.firstChild.nodeValue=e}}}function c(e,t,l){let r=[];let i=[];let o=[];let a=[];let u=l.head.style;let d=new Map;for(const n of e.children){d.set(n.outerHTML,n)}for(const s of t.children){let e=d.has(s.outerHTML);let t=l.head.shouldReAppend(s);let n=l.head.shouldPreserve(s);if(e||n){if(t){i.push(s)}else{d.delete(s.outerHTML);o.push(s)}}else{if(u==="append"){if(t){i.push(s);a.push(s)}}else{if(l.head.shouldRemove(s)!==false){i.push(s)}}}}a.push(...d.values());m("to append: ",a);let f=[];for(const c of a){m("adding: ",c);let n=document.createRange().createContextualFragment(c.outerHTML).firstChild;m(n);if(l.callbacks.beforeNodeAdded(n)!==false){if(n.href||n.src){let t=null;let e=new Promise(function(e){t=e});n.addEventListener("load",function(){t()});f.push(e)}t.appendChild(n);l.callbacks.afterNodeAdded(n);r.push(n)}}for(const h of i){if(l.callbacks.beforeNodeRemoved(h)!==false){t.removeChild(h);l.callbacks.afterNodeRemoved(h)}}l.head.afterHeadMorphed(t,{added:r,kept:o,removed:i});return f}function m(){}function t(){}function h(e){let t={};Object.assign(t,n);Object.assign(t,e);t.callbacks={};Object.assign(t.callbacks,n.callbacks);Object.assign(t.callbacks,e.callbacks);t.head={};Object.assign(t.head,n.head);Object.assign(t.head,e.head);return t}function p(e,t,n){n=h(n);return{target:e,newContent:t,config:n,morphStyle:n.morphStyle,ignoreActive:n.ignoreActive,ignoreActiveValue:n.ignoreActiveValue,idMap:C(e,t),deadIds:new Set,callbacks:n.callbacks,head:n.head}}function b(e,t,n){if(e==null||t==null){return false}if(e.nodeType===t.nodeType&&e.tagName===t.tagName){if(e.id!==""&&e.id===t.id){return true}else{return L(n,e,t)>0}}return false}function g(e,t){if(e==null||t==null){return false}return e.nodeType===t.nodeType&&e.tagName===t.tagName}function v(t,e,n){while(t!==e){let e=t;t=t.nextSibling;T(e,n)}H(n,e);return e.nextSibling}function A(n,e,l,r,i){let o=L(i,l,e);let t=null;if(o>0){let e=r;let t=0;while(e!=null){if(b(l,e,i)){return e}t+=L(i,e,n);if(t>o){return null}e=e.nextSibling}}return t}function S(e,t,n,l,r){let i=l;let o=n.nextSibling;let a=0;while(i!=null){if(L(r,i,e)>0){return null}if(g(n,i)){return i}if(g(o,i)){a++;o=o.nextSibling;if(a>=2){return null}}i=i.nextSibling}return i}function k(n){let l=new DOMParser;let e=n.replace(/<svg(\\s[^>]*>|>)([\\s\\S]*?)<\\/svg>/gim,"");if(e.match(/<\\/html>/)||e.match(/<\\/head>/)||e.match(/<\\/body>/)){let t=l.parseFromString(n,"text/html");if(e.match(/<\\/html>/)){t.generatedByIdiomorph=true;return t}else{let e=t.firstChild;if(e){e.generatedByIdiomorph=true;return e}else{return null}}}else{let e=l.parseFromString("<body><template>"+n+"</template></body>","text/html");let t=e.body.querySelector("template").content;t.generatedByIdiomorph=true;return t}}function y(e){if(e==null){const t=document.createElement("div");return t}else if(e.generatedByIdiomorph){return e}else if(e instanceof Node){const t=document.createElement("div");t.append(e);return t}else{const t=document.createElement("div");for(const n of[...e]){t.append(n)}return t}}function N(e,t,n){let l=[];let r=[];while(e!=null){l.push(e);e=e.previousSibling}while(l.length>0){let e=l.pop();r.push(e);t.parentElement.insertBefore(e,t)}r.push(t);while(n!=null){l.push(n);r.push(n);n=n.nextSibling}while(l.length>0){t.parentElement.insertBefore(l.pop(),t.nextSibling)}return r}function M(e,t,n){let l;l=e.firstChild;let r=l;let i=0;while(l){let e=w(l,t,n);if(e>i){r=l;i=e}l=l.nextSibling}return r}function w(e,t,n){if(g(e,t)){return.5+L(n,e,t)}return 0}function T(e,t){H(t,e);if(t.callbacks.beforeNodeRemoved(e)===false)return;e.remove();t.callbacks.afterNodeRemoved(e)}function E(e,t){return!e.deadIds.has(t)}function x(e,t,n){let l=e.idMap.get(n)||o;return l.has(t)}function H(e,t){let n=e.idMap.get(t)||o;for(const l of n){e.deadIds.add(l)}}function L(e,t,n){let l=e.idMap.get(t)||o;let r=0;for(const i of l){if(E(e,i)&&x(e,i,n)){++r}}return r}function R(e,n){let l=e.parentElement;let t=e.querySelectorAll("[id]");for(const r of t){let t=r;while(t!==l&&t!=null){let e=n.get(t);if(e==null){e=new Set;n.set(t,e)}e.add(r.id);t=t.parentElement}}}function C(e,t){let n=new Map;R(e,n);R(t,n);return n}return{morph:e,defaults:n}}();`;



================================================
FILE: apps/app/src/components/generative-ui/meeting-time-picker.tsx
================================================
import { useState } from "react";

export interface TimeSlot {
  date: string;
  time: string;
  duration?: string;
}

export interface MeetingTimePickerProps {
  status: "inProgress" | "executing" | "complete";
  respond?: (response: string) => void;
  reasonForScheduling?: string;
  meetingDuration?: number;
  title?: string;
  timeSlots?: TimeSlot[];
}

export function MeetingTimePicker({
  status,
  respond,
  reasonForScheduling,
  meetingDuration,
  title = "Schedule a Meeting",
  timeSlots = [
    { date: "Tomorrow", time: "2:00 PM", duration: "30 min" },
    { date: "Friday", time: "10:00 AM", duration: "30 min" },
    { date: "Next Monday", time: "3:00 PM", duration: "30 min" },
  ]
}: MeetingTimePickerProps) {
  const displayTitle = reasonForScheduling || title;
  const slots = meetingDuration
    ? timeSlots.map((slot) => ({ ...slot, duration: `${meetingDuration} min` }))
    : timeSlots;
  const [selectedSlot, setSelectedSlot] = useState<TimeSlot | null>(null);
  const [declined, setDeclined] = useState(false);

  const handleSelectSlot = (slot: TimeSlot) => {
    setSelectedSlot(slot);
    respond?.(`Meeting scheduled for ${slot.date} at ${slot.time}${slot.duration ? ` (${slot.duration})` : ''}.`);
  };

  const handleDecline = () => {
    setDeclined(true);
    respond?.("The user declined all proposed meeting times. Please suggest alternative times or ask for their availability.");
  };

  return (
    <div className="rounded-2xl shadow-lg max-w-md w-full border dark:border-zinc-700 mx-auto mb-6 bg-white dark:bg-zinc-800">
      <div className="backdrop-blur-md p-8 w-full rounded-2xl">
        {/* Show confirmation or prompt */}
        {selectedSlot ? (
          <div className="text-center">
            <div className="text-7xl mb-4">📅</div>
            <h2 className="text-2xl font-bold mb-2 dark:text-white">
              Meeting Scheduled
            </h2>
            <p className="text-gray-600 dark:text-zinc-400 mb-2">
              {selectedSlot.date} at {selectedSlot.time}
            </p>
            {selectedSlot.duration && (
              <p className="text-sm text-gray-500 dark:text-zinc-400">
                Duration: {selectedSlot.duration}
              </p>
            )}
          </div>
        ) : declined ? (
          <div className="text-center">
            <div className="text-7xl mb-4">🔄</div>
            <h2 className="text-2xl font-bold mb-2 dark:text-white">
              No Time Selected
            </h2>
            <p className="text-gray-600 dark:text-zinc-400">
              Let me find a better time that works for you
            </p>
          </div>
        ) : (
          <>
            <div className="text-center mb-6">
              <div className="text-7xl mb-4">🗓️</div>
              <h2 className="text-2xl font-bold mb-2 dark:text-white">
                {displayTitle}
              </h2>
              <p className="text-gray-600 dark:text-zinc-400">
                Select a time that works for you
              </p>
            </div>

            {/* Time slot options */}
            {status === "executing" && (
              <div className="space-y-3">
                {slots.map((slot, index) => (
                  <button
                    key={index}
                    onClick={() => handleSelectSlot(slot)}
                    className="w-full px-6 py-4 rounded-xl font-medium
                      border-2 border-gray-200 dark:border-zinc-600 hover:border-blue-500 dark:hover:border-blue-400
                      shadow-sm hover:shadow-md transition-all cursor-pointer
                      hover:scale-102 active:scale-98
                      flex justify-between items-center
                      hover:bg-blue-50 dark:hover:bg-blue-900/30"
                    style={{
                      animation: "fadeSlideUp 0.4s ease-out both",
                      animationDelay: `${index * 80}ms`,
                    }}
                  >
                    <div className="text-left">
                      <div className="font-bold text-gray-900 dark:text-zinc-100">{slot.date}</div>
                      <div className="text-sm text-gray-600 dark:text-zinc-400">{slot.time}</div>
                    </div>
                    {slot.duration && (
                      <div className="text-sm text-gray-500 dark:text-zinc-400">{slot.duration}</div>
                    )}
                  </button>
                ))}

                <button
                  onClick={handleDecline}
                  className="w-full px-6 py-3 rounded-xl font-medium
                    text-gray-600 dark:text-zinc-400 hover:text-gray-800 dark:hover:text-zinc-200
                    transition-all cursor-pointer
                    hover:bg-gray-100 dark:hover:bg-zinc-700"
                  style={{
                    animation: "fadeSlideUp 0.4s ease-out both",
                    animationDelay: `${slots.length * 80}ms`,
                  }}
                >
                  None of these work
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}



================================================
FILE: apps/app/src/components/generative-ui/plan-card.tsx
================================================
"use client";

import { useEffect, useRef } from "react";

interface PlanCardProps {
  status: "executing" | "inProgress" | "complete";
  approach?: string;
  technology?: string;
  keyElements?: string[];
}

export function PlanCard({ status, approach, technology, keyElements }: PlanCardProps) {
  const detailsRef = useRef<HTMLDetailsElement>(null);
  const isRunning = status === "executing" || status === "inProgress";

  useEffect(() => {
    if (!detailsRef.current) return;
    detailsRef.current.open = isRunning;
  }, [isRunning]);

  const spinner = (
    <span className="inline-block h-3 w-3 rounded-full border-2 border-gray-400 border-t-transparent animate-spin" />
  );
  const checkmark = <span className="text-green-500 text-xs">✓</span>;

  return (
    <div className="my-2 text-sm">
      <details ref={detailsRef} open>
        <summary className="flex items-center gap-2 text-gray-600 dark:text-gray-400 cursor-pointer list-none">
          {isRunning ? spinner : checkmark}
          <span className="font-medium">
            {isRunning ? "Planning visualization…" : `Plan: ${technology || "visualization"}`}
          </span>
          <span className="text-[10px]">▼</span>
        </summary>
        {approach && (
          <div className="pl-5 mt-1.5 space-y-1.5 text-xs text-gray-500 dark:text-zinc-400">
            {technology && (
              <span className="inline-block px-1.5 py-0.5 rounded bg-gray-100 dark:bg-zinc-700 text-gray-600 dark:text-zinc-300 font-medium text-[11px]">
                {technology}
              </span>
            )}
            <p className="text-gray-600 dark:text-gray-400">{approach}</p>
            {keyElements && keyElements.length > 0 && (
              <ul className="list-disc pl-4 space-y-0.5">
                {keyElements.map((el, i) => (
                  <li key={i}>{el}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </details>
    </div>
  );
}



================================================
FILE: apps/app/src/components/generative-ui/widget-renderer.tsx
================================================
"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { z } from "zod";
import { ExportOverlay } from "./export-overlay";
import { IDIOMORPH_JS } from "./idiomorph-inline";

// ─── Zod Schema (CopilotKit parameter contract) ─────────────────────
export const WidgetRendererProps = z.object({
  title: z
    .string()
    .describe("Short title for the visualization, e.g. 'Binary Search' or 'Load Balancer Architecture'"),
  description: z
    .string()
    .describe("One-sentence explanation of what this visualization demonstrates"),
  html: z
    .string()
    .describe(
      "Self-contained HTML fragment with inline <style> and <script>. " +
        "Use CSS variables (var(--color-text-primary), etc.) for theming. " +
        "No external dependencies unless from allowed CDNs (cdnjs, esm.sh, jsdelivr, unpkg). " +
        "Include interactive controls where appropriate."
    ),
});

type WidgetRendererProps = z.infer<typeof WidgetRendererProps>;

// ─── Injected CSS: Theme Variables (Layer 3) ─────────────────────────
export const THEME_CSS = `
:root {
  --color-background-primary: #ffffff;
  --color-background-secondary: #f7f6f3;
  --color-background-tertiary: #efeee9;
  --color-background-info: #E6F1FB;
  --color-background-danger: #FCEBEB;
  --color-background-success: #EAF3DE;
  --color-background-warning: #FAEEDA;

  --color-text-primary: #1a1a1a;
  --color-text-secondary: #73726c;
  --color-text-tertiary: #9c9a92;
  --color-text-info: #185FA5;
  --color-text-danger: #A32D2D;
  --color-text-success: #3B6D11;
  --color-text-warning: #854F0B;

  --color-border-primary: rgba(0, 0, 0, 0.4);
  --color-border-secondary: rgba(0, 0, 0, 0.3);
  --color-border-tertiary: rgba(0, 0, 0, 0.15);
  --color-border-info: #185FA5;
  --color-border-danger: #A32D2D;
  --color-border-success: #3B6D11;
  --color-border-warning: #854F0B;

  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-serif: Georgia, "Times New Roman", serif;
  --font-mono: "SF Mono", "Fira Code", "Fira Mono", monospace;

  --border-radius-md: 8px;
  --border-radius-lg: 12px;
  --border-radius-xl: 16px;

  --p: var(--color-text-primary);
  --s: var(--color-text-secondary);
  --t: var(--color-text-tertiary);
  --bg2: var(--color-background-secondary);
  --b: var(--color-border-tertiary);
}

@media (prefers-color-scheme: dark) {
  :root {
    --color-background-primary: #1a1a18;
    --color-background-secondary: #2c2c2a;
    --color-background-tertiary: #222220;
    --color-background-info: #0C447C;
    --color-background-danger: #501313;
    --color-background-success: #173404;
    --color-background-warning: #412402;

    --color-text-primary: #e8e6de;
    --color-text-secondary: #9c9a92;
    --color-text-tertiary: #73726c;
    --color-text-info: #85B7EB;
    --color-text-danger: #F09595;
    --color-text-success: #97C459;
    --color-text-warning: #EF9F27;

    --color-border-primary: rgba(255, 255, 255, 0.4);
    --color-border-secondary: rgba(255, 255, 255, 0.3);
    --color-border-tertiary: rgba(255, 255, 255, 0.15);
    --color-border-info: #85B7EB;
    --color-border-danger: #F09595;
    --color-border-success: #97C459;
    --color-border-warning: #EF9F27;
  }
}
`;

// ─── Injected CSS: SVG Pre-Built Classes (Layer 4) ───────────────────
export const SVG_CLASSES_CSS = `
svg text.t   { font: 400 14px var(--font-sans); fill: var(--p); }
svg text.ts  { font: 400 12px var(--font-sans); fill: var(--s); }
svg text.th  { font: 500 14px var(--font-sans); fill: var(--p); }

svg .box > rect, svg .box > circle, svg .box > ellipse { fill: var(--bg2); stroke: var(--b); }
svg .node { cursor: pointer; }
svg .node:hover { opacity: 0.8; }
svg .arr { stroke: var(--s); stroke-width: 1.5; fill: none; }
svg .leader { stroke: var(--t); stroke-width: 0.5; stroke-dasharray: 4 4; fill: none; }

/* Purple */
svg .c-purple > rect, svg .c-purple > circle, svg .c-purple > ellipse,
svg rect.c-purple, svg circle.c-purple, svg ellipse.c-purple { fill: #EEEDFE; stroke: #534AB7; }
svg .c-purple text.th, svg .c-purple text.t { fill: #3C3489; }
svg .c-purple text.ts { fill: #534AB7; }

/* Teal */
svg .c-teal > rect, svg .c-teal > circle, svg .c-teal > ellipse,
svg rect.c-teal, svg circle.c-teal, svg ellipse.c-teal { fill: #E1F5EE; stroke: #0F6E56; }
svg .c-teal text.th, svg .c-teal text.t { fill: #085041; }
svg .c-teal text.ts { fill: #0F6E56; }

/* Coral */
svg .c-coral > rect, svg .c-coral > circle, svg .c-coral > ellipse,
svg rect.c-coral, svg circle.c-coral, svg ellipse.c-coral { fill: #FAECE7; stroke: #993C1D; }
svg .c-coral text.th, svg .c-coral text.t { fill: #712B13; }
svg .c-coral text.ts { fill: #993C1D; }

/* Pink */
svg .c-pink > rect, svg .c-pink > circle, svg .c-pink > ellipse,
svg rect.c-pink, svg circle.c-pink, svg ellipse.c-pink { fill: #FBEAF0; stroke: #993556; }
svg .c-pink text.th, svg .c-pink text.t { fill: #72243E; }
svg .c-pink text.ts { fill: #993556; }

/* Gray */
svg .c-gray > rect, svg .c-gray > circle, svg .c-gray > ellipse,
svg rect.c-gray, svg circle.c-gray, svg ellipse.c-gray { fill: #F1EFE8; stroke: #5F5E5A; }
svg .c-gray text.th, svg .c-gray text.t { fill: #444441; }
svg .c-gray text.ts { fill: #5F5E5A; }

/* Blue */
svg .c-blue > rect, svg .c-blue > circle, svg .c-blue > ellipse,
svg rect.c-blue, svg circle.c-blue, svg ellipse.c-blue { fill: #E6F1FB; stroke: #185FA5; }
svg .c-blue text.th, svg .c-blue text.t { fill: #0C447C; }
svg .c-blue text.ts { fill: #185FA5; }

/* Green */
svg .c-green > rect, svg .c-green > circle, svg .c-green > ellipse,
svg rect.c-green, svg circle.c-green, svg ellipse.c-green { fill: #EAF3DE; stroke: #3B6D11; }
svg .c-green text.th, svg .c-green text.t { fill: #27500A; }
svg .c-green text.ts { fill: #3B6D11; }

/* Amber */
svg .c-amber > rect, svg .c-amber > circle, svg .c-amber > ellipse,
svg rect.c-amber, svg circle.c-amber, svg ellipse.c-amber { fill: #FAEEDA; stroke: #854F0B; }
svg .c-amber text.th, svg .c-amber text.t { fill: #633806; }
svg .c-amber text.ts { fill: #854F0B; }

/* Red */
svg .c-red > rect, svg .c-red > circle, svg .c-red > ellipse,
svg rect.c-red, svg circle.c-red, svg ellipse.c-red { fill: #FCEBEB; stroke: #A32D2D; }
svg .c-red text.th, svg .c-red text.t { fill: #791F1F; }
svg .c-red text.ts { fill: #A32D2D; }

/* Dark mode overrides */
@media (prefers-color-scheme: dark) {
  svg text.t   { fill: #e8e6de; }
  svg text.ts  { fill: #9c9a92; }
  svg text.th  { fill: #e8e6de; }

  svg .c-purple > rect, svg .c-purple > circle, svg .c-purple > ellipse,
  svg rect.c-purple, svg circle.c-purple, svg ellipse.c-purple { fill: #3C3489; stroke: #AFA9EC; }
  svg .c-purple text.th, svg .c-purple text.t { fill: #CECBF6; }
  svg .c-purple text.ts { fill: #AFA9EC; }

  svg .c-teal > rect, svg .c-teal > circle, svg .c-teal > ellipse,
  svg rect.c-teal, svg circle.c-teal, svg ellipse.c-teal { fill: #085041; stroke: #5DCAA5; }
  svg .c-teal text.th, svg .c-teal text.t { fill: #9FE1CB; }
  svg .c-teal text.ts { fill: #5DCAA5; }

  svg .c-coral > rect, svg .c-coral > circle, svg .c-coral > ellipse,
  svg rect.c-coral, svg circle.c-coral, svg ellipse.c-coral { fill: #712B13; stroke: #F0997B; }
  svg .c-coral text.th, svg .c-coral text.t { fill: #F5C4B3; }
  svg .c-coral text.ts { fill: #F0997B; }

  svg .c-pink > rect, svg .c-pink > circle, svg .c-pink > ellipse,
  svg rect.c-pink, svg circle.c-pink, svg ellipse.c-pink { fill: #72243E; stroke: #ED93B1; }
  svg .c-pink text.th, svg .c-pink text.t { fill: #F4C0D1; }
  svg .c-pink text.ts { fill: #ED93B1; }

  svg .c-gray > rect, svg .c-gray > circle, svg .c-gray > ellipse,
  svg rect.c-gray, svg circle.c-gray, svg ellipse.c-gray { fill: #444441; stroke: #B4B2A9; }
  svg .c-gray text.th, svg .c-gray text.t { fill: #D3D1C7; }
  svg .c-gray text.ts { fill: #B4B2A9; }

  svg .c-blue > rect, svg .c-blue > circle, svg .c-blue > ellipse,
  svg rect.c-blue, svg circle.c-blue, svg ellipse.c-blue { fill: #0C447C; stroke: #85B7EB; }
  svg .c-blue text.th, svg .c-blue text.t { fill: #B5D4F4; }
  svg .c-blue text.ts { fill: #85B7EB; }

  svg .c-green > rect, svg .c-green > circle, svg .c-green > ellipse,
  svg rect.c-green, svg circle.c-green, svg ellipse.c-green { fill: #27500A; stroke: #97C459; }
  svg .c-green text.th, svg .c-green text.t { fill: #C0DD97; }
  svg .c-green text.ts { fill: #97C459; }

  svg .c-amber > rect, svg .c-amber > circle, svg .c-amber > ellipse,
  svg rect.c-amber, svg circle.c-amber, svg ellipse.c-amber { fill: #633806; stroke: #EF9F27; }
  svg .c-amber text.th, svg .c-amber text.t { fill: #FAC775; }
  svg .c-amber text.ts { fill: #EF9F27; }

  svg .c-red > rect, svg .c-red > circle, svg .c-red > ellipse,
  svg rect.c-red, svg circle.c-red, svg ellipse.c-red { fill: #791F1F; stroke: #F09595; }
  svg .c-red text.th, svg .c-red text.t { fill: #F7C1C1; }
  svg .c-red text.ts { fill: #F09595; }
}
`;

// ─── Injected CSS: Form Element Styles (Layer 5) ─────────────────────
export const FORM_STYLES_CSS = `
* { box-sizing: border-box; margin: 0; }

html { background: transparent; }

body {
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.7;
  color: var(--color-text-primary);
  background: transparent;
  -webkit-font-smoothing: antialiased;
}

button {
  font-family: inherit;
  font-size: 14px;
  padding: 6px 16px;
  border: 0.5px solid var(--color-border-secondary);
  border-radius: var(--border-radius-md);
  background: transparent;
  color: var(--color-text-primary);
  cursor: pointer;
  transition: background 0.15s, transform 0.1s;
}
button:hover { background: var(--color-background-secondary); }
button:active { transform: scale(0.98); }

input[type="text"],
input[type="number"],
input[type="email"],
input[type="search"],
textarea,
select {
  font-family: inherit;
  font-size: 14px;
  padding: 6px 12px;
  height: 36px;
  border: 0.5px solid var(--color-border-tertiary);
  border-radius: var(--border-radius-md);
  background: var(--color-background-primary);
  color: var(--color-text-primary);
  transition: border-color 0.15s;
}
input:hover, textarea:hover, select:hover { border-color: var(--color-border-secondary); }
input:focus, textarea:focus, select:focus {
  outline: none;
  border-color: var(--color-border-primary);
  box-shadow: 0 0 0 3px rgba(0, 0, 0, 0.06);
}
textarea { height: auto; min-height: 80px; resize: vertical; }
input::placeholder, textarea::placeholder { color: var(--color-text-tertiary); }

input[type="range"] {
  -webkit-appearance: none;
  appearance: none;
  height: 4px;
  background: var(--color-border-tertiary);
  border-radius: 2px;
  border: none;
  outline: none;
}
input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 18px; height: 18px;
  border-radius: 50%;
  background: var(--color-background-primary);
  border: 0.5px solid var(--color-border-secondary);
  cursor: pointer;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}
input[type="range"]::-moz-range-thumb {
  width: 18px; height: 18px;
  border-radius: 50%;
  background: var(--color-background-primary);
  border: 0.5px solid var(--color-border-secondary);
  cursor: pointer;
}

input[type="checkbox"], input[type="radio"] {
  width: 16px; height: 16px;
  accent-color: var(--color-text-info);
}

a { color: var(--color-text-info); text-decoration: none; }
a:hover { text-decoration: underline; }

/* First render: stagger all children */
#content.initial-render > * {
  animation: fadeSlideIn 0.4s ease-out both;
}
#content.initial-render > *:nth-child(1) { animation-delay: 0s; }
#content.initial-render > *:nth-child(2) { animation-delay: 0.06s; }
#content.initial-render > *:nth-child(3) { animation-delay: 0.12s; }
#content.initial-render > *:nth-child(4) { animation-delay: 0.18s; }
#content.initial-render > *:nth-child(5) { animation-delay: 0.24s; }
#content.initial-render > *:nth-child(n+6) { animation-delay: 0.3s; }

/* Subsequent morphs: only new elements animate in */
.morph-enter {
  animation: fadeSlideIn 0.4s ease-out both;
}

@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}
`;

// ─── Injected JS: Bridge Functions + Auto-Resize (Layers 1 & 6) ─────
const BRIDGE_JS = `
// Bridge: sendPrompt
window.sendPrompt = function(text) {
  window.parent.postMessage({ type: 'send-prompt', text: text }, '*');
};

// Bridge: openLink
window.openLink = function(url) {
  window.parent.postMessage({ type: 'open-link', url: url }, '*');
};

// Intercept <a> clicks
document.addEventListener('click', function(e) {
  var a = e.target.closest('a[href]');
  if (a && a.href.startsWith('http')) {
    e.preventDefault();
    window.parent.postMessage({ type: 'open-link', url: a.href }, '*');
  }
});

// Listen for streaming content updates from parent
window.addEventListener('message', function(e) {
  if (e.source !== window.parent) return;
  if (e.data && e.data.type === 'update-content') {
    var content = document.getElementById('content');
    if (!content) return;

    // Strip script tags from HTML before inserting — scripts are handled separately below
    var rawHtml = e.data.html;
    var tmp = document.createElement('div');
    tmp.innerHTML = rawHtml;
    var incomingScripts = [];
    var scriptOpens = (rawHtml.match(/<script[\\s>]/gi) || []).length;
    var scriptCloses = (rawHtml.match(/<\\/script>/gi) || []).length;
    var allScriptsClosed = scriptOpens <= scriptCloses;
    tmp.querySelectorAll('script').forEach(function(s) {
      incomingScripts.push({ src: s.src, text: s.textContent, type: s.type || '' });
      s.remove();
    });

    // Reset tracking when content is cleared (new streaming session)
    if (!tmp.innerHTML.trim()) {
      content.removeAttribute('data-has-content');
      content.innerHTML = '';
      reportHeight();
      return;
    }

    // First render: add stagger class for initial entrance animation
    var isFirstRender = !content.hasAttribute('data-has-content');
    if (isFirstRender) {
      content.classList.add('initial-render');
      content.setAttribute('data-has-content', '1');
      setTimeout(function() { content.classList.remove('initial-render'); }, 800);
    }

    // Use idiomorph to diff/patch DOM (preserves existing nodes, no flicker)
    if (window.Idiomorph) {
      try {
        Idiomorph.morph(content, tmp, {
          morphStyle: 'innerHTML',
          callbacks: {
            beforeNodeAdded: function(node) {
              // Tag new element nodes for entrance animation
              if (node.nodeType === 1) {
                node.classList.add('morph-enter');
                node.addEventListener('animationend', function() {
                  node.classList.remove('morph-enter');
                }, { once: true });
              }
            }
          }
        });
      } catch (err) {
        // Fallback: full replacement on morph failure
        content.innerHTML = tmp.innerHTML;
      }
    } else {
      content.innerHTML = tmp.innerHTML;
    }

    // Execute only new scripts — skip entirely while a <script> tag is still streaming.
    // External scripts (src) are loaded sequentially and we wait for each to finish
    // before running subsequent scripts, so inline code can use libraries like Three.js.
    if (allScriptsClosed) {
      (function runScripts(scripts, idx) {
        if (idx >= scripts.length) return;
        var scriptInfo = scripts[idx];
        var key = scriptInfo.src || scriptInfo.text;
        if (!key || !key.trim()) { runScripts(scripts, idx + 1); return; }
        var hash = btoa(unescape(encodeURIComponent(key))).slice(0, 16).replace(/[^a-zA-Z0-9]/g, '');
        if (!hash || content.getAttribute('data-exec-' + hash)) { runScripts(scripts, idx + 1); return; }
        content.setAttribute('data-exec-' + hash, '1');
        try {
          var newScript = document.createElement('script');
          // Auto-detect ES module syntax: if the script contains import/export
          // statements but lacks type="module", promote it so the import map applies.
          var effectiveType = scriptInfo.type;
          if (!effectiveType && scriptInfo.text && /\\b(import\\s|export\\s|import\\()/.test(scriptInfo.text)) {
            effectiveType = 'module';
          }
          if (effectiveType) newScript.type = effectiveType;
          if (scriptInfo.src) {
            newScript.src = scriptInfo.src;
            newScript.onload = function() { runScripts(scripts, idx + 1); };
            newScript.onerror = function() { runScripts(scripts, idx + 1); };
            content.appendChild(newScript);
          } else {
            newScript.textContent = scriptInfo.text;
            content.appendChild(newScript);
            runScripts(scripts, idx + 1);
          }
        } catch(e) {
          console.warn('[widget] script exec failed:', e);
          runScripts(scripts, idx + 1);
        }
      })(incomingScripts, 0);
    }
    reportHeight();
  }
});

// Auto-resize: report content height to host.
// Clone the content off-screen so viewport-relative children (100vh, 100%)
// don't inflate the reading and we never mutate the visible DOM (which would
// re-trigger ResizeObserver and risk an infinite loop).
function reportHeight() {
  var content = document.getElementById('content');
  if (!content) return;
  var clone = content.cloneNode(true);
  clone.style.cssText = 'position:fixed;top:-9999px;left:-9999px;width:' + content.offsetWidth + 'px;height:auto;overflow:hidden;visibility:hidden;pointer-events:none;';
  document.body.appendChild(clone);
  var h = clone.scrollHeight;
  document.body.removeChild(clone);
  window.parent.postMessage({ type: 'widget-resize', height: h }, '*');
}
var ro = new ResizeObserver(reportHeight);
ro.observe(document.getElementById('content') || document.body);
window.addEventListener('load', reportHeight);
// Periodic reports during initial load
var _resizeInterval = setInterval(reportHeight, 200);
setTimeout(function() { clearInterval(_resizeInterval); }, 15000);
`;

// ─── Document Assembly ───────────────────────────────────────────────
/** Empty shell or shell with initial content — iframe loads once, content streamed via postMessage */
function assembleShell(initialHtml: string = ""): string {
  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script type="importmap">
  {
    "imports": {
      "three": "https://esm.sh/three",
      "three/": "https://esm.sh/three/",
      "gsap": "https://esm.sh/gsap",
      "gsap/": "https://esm.sh/gsap/",
      "d3": "https://esm.sh/d3",
      "d3/": "https://esm.sh/d3/",
      "chart.js": "https://esm.sh/chart.js",
      "chart.js/": "https://esm.sh/chart.js/"
    }
  }
  </script>
  <meta http-equiv="Content-Security-Policy" content="
    default-src 'self';
    script-src 'unsafe-inline' 'unsafe-eval'
      https://cdnjs.cloudflare.com
      https://esm.sh
      https://cdn.jsdelivr.net
      https://unpkg.com;
    style-src 'unsafe-inline';
    img-src 'self' data: blob:;
    font-src 'self' data:;
    connect-src 'self'
      https://cdnjs.cloudflare.com
      https://esm.sh
      https://cdn.jsdelivr.net
      https://unpkg.com;
  ">
  <style>
    ${THEME_CSS}
    ${SVG_CLASSES_CSS}
    ${FORM_STYLES_CSS}
  </style>
</head>
<body>
  <div id="content">
    ${initialHtml}
  </div>
  <script>${IDIOMORPH_JS}</script>
  <script>
    ${BRIDGE_JS}
  </script>
</body>
</html>`;
}

// ─── Loading Phrases ─────────────────────────────────────────────────
const LOADING_PHRASES = [
  "Sketching pixels",
  "Wiring up nodes",
  "Painting gradients",
  "Compiling visuals",
  "Arranging atoms",
  "Rendering magic",
  "Polishing edges",
];

function useLoadingPhrase(active: boolean) {
  const [index, setIndex] = useState(0);
  useEffect(() => {
    if (!active) return;
    const interval = setInterval(() => {
      setIndex((i) => (i + 1) % LOADING_PHRASES.length);
    }, 1800);
    return () => clearInterval(interval);
  }, [active]);
  return LOADING_PHRASES[index];
}

// ─── React Component ─────────────────────────────────────────────────

export function WidgetRenderer({ title, html }: WidgetRendererProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [height, setHeight] = useState(0);
  const [loaded, setLoaded] = useState(false);
  // Whether the iframe shell has been initialized
  const shellReadyRef = useRef(false);
  // Track the last html sent to the iframe to avoid redundant updates
  const committedHtmlRef = useRef("");
  // Tracks whether html content has settled (stopped changing)
  const [htmlSettled, setHtmlSettled] = useState(false);
  const [prevHtml, setPrevHtml] = useState(html);
  const settledTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const fadeTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [fadingOut, setFadingOut] = useState(false);

  const handleMessage = useCallback((e: MessageEvent) => {
    // Only handle messages from our own iframe
    if (
      iframeRef.current &&
      e.source === iframeRef.current.contentWindow &&
      e.data?.type === "widget-resize" &&
      typeof e.data.height === "number"
    ) {
      setHeight(Math.max(50, Math.min(e.data.height, 4000)));
    }
  }, []);

  useEffect(() => {
    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [handleMessage]);

  // Reset settled/fade state when html changes (adjust state during render)
  if (html !== prevHtml) {
    setPrevHtml(html);
    setHtmlSettled(false);
    setFadingOut(false);
  }

  // Initialize the iframe shell once when html first appears.
  // Shell loads EMPTY so partial streaming fragments (e.g. unclosed <style>)
  // can't break the bridge script. All content is streamed via postMessage.
  useEffect(() => {
    if (!html || !iframeRef.current) return;

    if (!shellReadyRef.current) {
      shellReadyRef.current = true;
      iframeRef.current.srcdoc = assembleShell();
      return;
    }

    // Wait for iframe to load before sending postMessage
    if (!loaded) return;

    // Stream content into existing iframe via postMessage
    if (html === committedHtmlRef.current) return;
    committedHtmlRef.current = html;

    const iframe = iframeRef.current;
    if (iframe.contentWindow) {
      // targetOrigin "*" is required: sandboxed iframes may have a null origin
      // depending on browser, so no specific origin can be used.
      iframe.contentWindow.postMessage(
        { type: "update-content", html },
        "*"
      );
    }
  }, [html, loaded]);

  // Detect when html has stopped changing (streaming complete).
  // Resets a debounce timer on every html update — settles after 800ms of no changes.
  useEffect(() => {
    if (!html) return;
    if (settledTimerRef.current) clearTimeout(settledTimerRef.current);
    if (fadeTimerRef.current) clearTimeout(fadeTimerRef.current);
    settledTimerRef.current = setTimeout(() => {
      setHtmlSettled(true);
      setFadingOut(true);
      fadeTimerRef.current = setTimeout(() => {
        setFadingOut(false);
      }, 600);
    }, 800);
    return () => {
      if (settledTimerRef.current) clearTimeout(settledTimerRef.current);
      if (fadeTimerRef.current) clearTimeout(fadeTimerRef.current);
    };
  }, [html]);

  // Fallback: if iframe has html but hasn't reported a height after 4s, force-show
  useEffect(() => {
    if (!html || (loaded && height > 0)) return;
    const timeout = setTimeout(() => {
      setLoaded(true);
      setHeight((h) => (h > 0 ? h : 500));
    }, 4000);
    return () => clearTimeout(timeout);
  }, [html, loaded, height]);

  // Show the iframe as soon as we have html (shell initializes on first html)
  const showIframe = !!html;
  // Streaming is active until html has stopped changing
  const isStreaming = !!html && !htmlSettled;
  const loadingPhrase = useLoadingPhrase(isStreaming);
  const showStreamingIndicator = isStreaming || fadingOut;

  return (
    <div className="w-full my-3">
      {/* Loading phrases — sits above the widget, fades out when ready */}
      {showStreamingIndicator && (
        <div
          className="mb-2 transition-all duration-500 ease-out"
          style={{
            opacity: isStreaming ? 1 : 0,
            maxHeight: isStreaming ? 32 : 0,
            overflow: "hidden",
          }}
        >
          <div className="flex items-center gap-2">
            <div
              style={{
                width: 12,
                height: 12,
                borderRadius: "50%",
                border: "2px solid var(--color-border-light, rgba(0,0,0,0.1))",
                borderTopColor: "var(--color-lilac-dark, #6366f1)",
                animation: "spin 0.8s linear infinite",
                flexShrink: 0,
              }}
            />
            <span
              className="text-[12px] font-medium"
              style={{ color: "var(--text-secondary, #666)" }}
            >
              {loadingPhrase}...
            </span>
          </div>
        </div>
      )}

      <ExportOverlay
        title={title}
        html={html}
        componentType="widgetRenderer"
        ready={!!html && htmlSettled}
      >
        {/* Iframe: always mounted so ref is stable; srcdoc set once,
            content streamed via postMessage for progressive rendering. */}
        <iframe
          ref={iframeRef}
          // allow-same-origin is required for import maps to work in srcdoc iframes.
          // Safe here because no auth/session data is exposed client-side.
          // See: https://github.com/CopilotKit/OpenGenerativeUI/issues/3
          sandbox="allow-scripts allow-same-origin"
          className="w-full border-0"
          onLoad={() => setLoaded(true)}
          style={{
            height: showIframe ? (height > 0 ? height : 300) : 0,
            overflow: "hidden",
            background: "transparent",
            opacity: showIframe ? 1 : 0,
            transition: "height 200ms ease-out",
            display: html ? undefined : "none",
          }}
          title={title}
        />
      </ExportOverlay>
    </div>
  );
}



================================================
FILE: apps/app/src/components/generative-ui/charts/bar-chart.tsx
================================================
import { BarChart as RechartsBarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { z } from 'zod';
import { CHART_COLORS, CHART_CONFIG } from './config';
import { ExportOverlay } from '../export-overlay';

export const BarChartProps = z.object({
  title: z.string().describe("Chart title"),
  description: z.string().describe("Brief description or subtitle"),
  data: z.array(
    z.object({
      label: z.string(),
      value: z.number(),
    }),
  ),
});

type BarChartProps = z.infer<typeof BarChartProps>;

export function BarChart({ title, description, data }: BarChartProps) {
  const hasData = data && Array.isArray(data) && data.length > 0;

  if (!hasData) {
    return (
      <div className="rounded-xl border dark:border-zinc-700 shadow-sm p-6 max-w-2xl mx-auto my-6 bg-[var(--background)]">
        <div className="mb-4">
          <h3 className="text-xl font-bold dark:text-white">{title}</h3>
          <p className="text-sm text-gray-600 dark:text-zinc-400">{description}</p>
        </div>
        <p className="text-gray-500 dark:text-zinc-400 text-center py-8">No data available</p>
      </div>
    );
  }

  // Add colors to data
  const coloredData = data.map((entry, index) => ({
    ...entry,
    fill: CHART_COLORS[index % CHART_COLORS.length]
  }));

  return (
    <ExportOverlay
      title={title}
      componentType="barChart"
      componentData={{ title, description, data }}
    >
      <div className="rounded-xl border dark:border-zinc-700 shadow-sm p-6 max-w-2xl mx-auto my-6 bg-[var(--background)]">
        <div className="mb-4">
          <h3 className="text-xl font-bold dark:text-white">{title}</h3>
          <p className="text-sm text-gray-600 dark:text-zinc-400">{description}</p>
        </div>

        <ResponsiveContainer width="100%" height={300}>
          <RechartsBarChart data={coloredData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
            <XAxis
              dataKey="label"
              tick={{ fontSize: 12 }}
              stroke="var(--chart-axis)"
            />
            <YAxis
              tick={{ fontSize: 12 }}
              stroke="var(--chart-axis)"
            />
            <Tooltip contentStyle={CHART_CONFIG.tooltipStyle} />
            <Bar isAnimationActive={true} animationDuration={800} animationEasing="ease-out" dataKey="value" radius={[4, 4, 0, 0]} />
          </RechartsBarChart>
        </ResponsiveContainer>
      </div>
    </ExportOverlay>
  );
}



================================================
FILE: apps/app/src/components/generative-ui/charts/config.ts
================================================
export const CHART_COLORS = [
  '#3b82f6', // blue
  '#8b5cf6', // purple
  '#ec4899', // pink
  '#f59e0b', // amber
  '#10b981', // emerald
  '#06b6d4', // cyan
  '#f97316', // orange
];

export const CHART_CONFIG = {
  tooltipStyle: {
    backgroundColor: 'var(--chart-tooltip-bg)',
    border: '1px solid var(--chart-tooltip-border)',
    borderRadius: '8px',
    padding: '8px 12px',
    color: 'var(--foreground)',
  }
};



================================================
FILE: apps/app/src/components/generative-ui/charts/pie-chart.tsx
================================================
import {
  PieChart as RechartsPieChart,
  Pie,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { z } from "zod";
import { CHART_COLORS, CHART_CONFIG } from "./config";
import { ExportOverlay } from "../export-overlay";

export const PieChartProps = z.object({
  title: z.string().describe("Chart title"),
  description: z.string().describe("Brief description or subtitle"),
  data: z.array(
    z.object({
      label: z.string(),
      value: z.number(),
    }),
  ),
});

type PieChartProps = z.infer<typeof PieChartProps>;

export function PieChart({ title, description, data }: PieChartProps) {
  const hasData = data && Array.isArray(data) && data.length > 0;

  if (!hasData) {
    return (
      <div className="rounded-xl border dark:border-zinc-700 shadow-sm p-6 max-w-lg mx-auto my-6 bg-[var(--background)]">
        <div className="mb-4">
          <h3 className="text-xl font-bold dark:text-white">{title}</h3>
          <p className="text-sm text-gray-600 dark:text-zinc-400">
            {description}
          </p>
        </div>
        <p className="text-gray-500 dark:text-zinc-400 text-center py-8">
          No data available
        </p>
      </div>
    );
  }

  // Add colors to data
  const coloredData = data.map((entry, index) => ({
    ...entry,
    fill: CHART_COLORS[index % CHART_COLORS.length],
  }));

  return (
    <ExportOverlay
      title={title}
      componentType="pieChart"
      componentData={{ title, description, data }}
    >
      <div className="rounded-xl border dark:border-zinc-700 shadow-sm p-6 max-w-lg mx-auto my-6 bg-[var(--background)]">
        <div className="mb-4">
          <h3 className="text-xl font-bold dark:text-white">{title}</h3>
          <p className="text-sm text-gray-600 dark:text-zinc-400">
            {description}
          </p>
        </div>

        <ResponsiveContainer width="100%" height={300}>
          <RechartsPieChart>
            <Pie
              data={coloredData}
              dataKey="value"
              nameKey="label"
              cx="50%"
              cy="50%"
              outerRadius={100}
              isAnimationActive={true}
              animationDuration={800}
              animationEasing="ease-out"
              animationBegin={200}
            />
            <Tooltip contentStyle={CHART_CONFIG.tooltipStyle} />
          </RechartsPieChart>
        </ResponsiveContainer>

        {/* Legend */}
        <div className="mt-4 grid grid-cols-2 gap-2">
          {data.map((item, index) => (
            <div key={index} className="flex items-center gap-2">
              <div
                className="w-3 h-3 rounded-sm"
                style={{
                  backgroundColor: CHART_COLORS[index % CHART_COLORS.length],
                }}
              />
              <span className="text-sm dark:text-zinc-300">{item.label}</span>
            </div>
          ))}
        </div>
      </div>
    </ExportOverlay>
  );
}



================================================
FILE: apps/app/src/components/qr-modal/index.tsx
================================================
"use client";

import { useEffect, useMemo, useState } from "react";
import { QRCodeSVG } from "qrcode.react";

/* ------------------------------------------------------------------ */
/*  Hook: resolves the pick URL (uses LAN IP on localhost for phones)  */
/* ------------------------------------------------------------------ */
function usePickUrl(sessionId: string) {
  const isLocalhost =
    typeof window !== "undefined" &&
    (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1");

  // LAN IP resolved once (only used on localhost)
  const [lanIp, setLanIp] = useState<string | null>(null);

  useEffect(() => {
    if (!isLocalhost) return;
    fetch("/api/pick/ip")
      .then((r) => r.json())
      .then((data) => { if (data.ip) setLanIp(data.ip); })
      .catch(() => {});
  }, [isLocalhost]);

  return useMemo(() => {
    if (!sessionId || typeof window === "undefined") return "";
    if (isLocalhost && lanIp) {
      return `http://${lanIp}:${window.location.port}/pick?session=${sessionId}`;
    }
    return `${window.location.origin}/pick?session=${sessionId}`;
  }, [sessionId, isLocalhost, lanIp]);
}

/* ------------------------------------------------------------------ */
/*  QR Modal                                                          */
/* ------------------------------------------------------------------ */
export function QrModal({
  isOpen,
  onClose,
  sessionId,
  scanStatus,
}: {
  isOpen: boolean;
  onClose: () => void;
  sessionId: string;
  scanStatus: "waiting" | "scanned" | "picked";
}) {
  const pickUrl = usePickUrl(sessionId);

  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        style={{
          position: "fixed",
          inset: 0,
          background: "rgba(0,0,0,0.45)",
          backdropFilter: "blur(4px)",
          zIndex: 100,
        }}
      />

      {/* Modal */}
      <div
        style={{
          position: "fixed",
          inset: 0,
          zIndex: 101,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: 24,
        }}
      >
        <div
          style={{
            background: "var(--surface-primary, #fff)",
            borderRadius: 20,
            boxShadow: "0 24px 48px rgba(0,0,0,0.18)",
            maxWidth: 380,
            width: "100%",
            padding: "32px 28px",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 20,
            position: "relative",
            fontFamily: "var(--font-family, 'Plus Jakarta Sans', system-ui, sans-serif)",
          }}
        >
          {/* Close button */}
          <button
            onClick={onClose}
            style={{
              position: "absolute",
              top: 14,
              right: 14,
              background: "none",
              border: "none",
              cursor: "pointer",
              color: "var(--text-secondary, #888)",
              padding: 4,
              lineHeight: 1,
              fontSize: 20,
            }}
            aria-label="Close"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>

          {/* Header */}
          <div style={{ textAlign: "center" }}>
            <h2
              style={{
                fontSize: 18,
                fontWeight: 700,
                margin: 0,
                color: "var(--text-primary, #111)",
              }}
            >
              Scan to Pick a Visualization
            </h2>
            <p
              style={{
                fontSize: 13,
                color: "var(--text-secondary, #888)",
                margin: "6px 0 0",
              }}
            >
              Scan with your phone to choose what the AI agent builds next
            </p>
          </div>

          {/* QR Code */}
          <div
            style={{
              background: "#fff",
              padding: 16,
              borderRadius: 14,
              border: "1px solid rgba(0,0,0,0.06)",
              boxShadow: "0 2px 8px rgba(0,0,0,0.04)",
            }}
          >
            {pickUrl ? (
              <QRCodeSVG value={pickUrl} size={200} level="M" />
            ) : (
              <div
                style={{
                  width: 200,
                  height: 200,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "#ccc",
                  fontSize: 13,
                }}
              >
                Loading...
              </div>
            )}
          </div>

          {/* Status */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              fontSize: 13,
              color: scanStatus === "waiting"
                ? "var(--text-secondary, #888)"
                : scanStatus === "scanned"
                  ? "#e6a817"
                  : "#1b936f",
              fontWeight: 500,
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: scanStatus === "waiting"
                  ? "var(--text-secondary, #888)"
                  : scanStatus === "scanned"
                    ? "#e6a817"
                    : "#1b936f",
                animation: scanStatus === "waiting" ? "pulse 2s infinite" : "none",
              }}
            />
            {scanStatus === "waiting" && "Waiting for scan..."}
            {scanStatus === "scanned" && "Scanned! Waiting for pick..."}
            {scanStatus === "picked" && "Pick received!"}
          </div>
        </div>
      </div>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
      `}</style>
    </>
  );
}

/* ------------------------------------------------------------------ */
/*  QR Button (for the top banner)                                    */
/* ------------------------------------------------------------------ */
export function QrButton({ onClick }: { onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 sm:py-2 rounded-full text-xs sm:text-sm font-medium no-underline whitespace-nowrap transition-all duration-150 hover:-translate-y-px cursor-pointer"
      style={{
        color: "var(--text-secondary)",
        border: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
        background: "var(--surface-primary, rgba(255,255,255,0.6))",
        fontFamily: "var(--font-family)",
      }}
      title="QR Code — Audience Pick"
    >
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round">
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="3" height="3" />
        <path d="M21 14h-3v3" />
        <path d="M18 21h3v-3" />
      </svg>
      <span className="hidden sm:inline">QR Pick</span>
    </button>
  );
}



================================================
FILE: apps/app/src/components/template-library/index.tsx
================================================
"use client";

import { useEffect } from "react";
import { useAgent } from "@copilotkit/react-core/v2";
import { TemplateCard } from "./template-card";
import { SEED_TEMPLATES, SEED_IDS } from "./seed-templates";

interface TemplateLibraryProps {
  open: boolean;
  onClose: () => void;
}

interface Template {
  id: string;
  name: string;
  description: string;
  html: string;
  data_description: string;
  component_type?: string;
  component_data?: Record<string, unknown>;
  version: number;
}

export function TemplateLibrary({ open, onClose }: TemplateLibraryProps) {
  const { agent } = useAgent();
  const agentTemplates: Template[] = agent.state?.templates || [];

  // Seed templates into agent state on first render so the backend can find them
  // via apply_template even when the user asks by name in chat (no pending_template).
  useEffect(() => {
    const missing = SEED_TEMPLATES.filter(
      (s) => !agentTemplates.some((t) => t.id === s.id)
    );
    if (missing.length > 0 && agent.state) {
      agent.setState({
        ...agent.state,
        templates: [...agentTemplates, ...missing],
      });
    }
    // Only run when agent state first becomes available
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [!!agent.state]);

  // Merge seed templates with user-saved ones for display
  const templates: Template[] = [
    ...SEED_TEMPLATES.filter((s) => !agentTemplates.some((t) => t.id === s.id)),
    ...agentTemplates,
  ];

  const handleApplyClick = (id: string) => {
    const template = templates.find((t) => t.id === id);
    if (!template) return;

    // Ensure template is in agent state so the backend can retrieve it via apply_template
    const stateTemplates = agentTemplates.some((t) => t.id === id)
      ? agentTemplates
      : [...agentTemplates, template];

    agent.setState({
      ...agent.state,
      templates: stateTemplates,
      pending_template: { id: template.id, name: template.name },
    });
    onClose();

    // Focus the chat textarea so user can start typing immediately
    setTimeout(() => {
      const textarea = document.querySelector<HTMLTextAreaElement>(
        '[data-testid="copilot-chat-textarea"]'
      );
      textarea?.focus();
    }, 100);
  };

  const handleDelete = (id: string) => {
    agent.setState({
      ...agent.state,
      templates: agentTemplates.filter((t) => t.id !== id),
    });
  };

  return (
    <>
      {/* Backdrop */}
      {open && (
        <div
          className="fixed inset-0 z-40"
          style={{ background: "rgba(0,0,0,0.3)", backdropFilter: "blur(2px)" }}
          onClick={onClose}
        />
      )}

      {/* Drawer panel */}
      <div
        className="fixed top-0 right-0 h-full z-50 flex flex-col transition-transform duration-300 ease-in-out"
        style={{
          width: 380,
          maxWidth: "90vw",
          transform: open ? "translateX(0)" : "translateX(100%)",
          background: "var(--surface-primary, #fff)",
          borderLeft: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
          boxShadow: open ? "-8px 0 30px rgba(0,0,0,0.1)" : "none",
        }}
      >
        {/* Header */}
        <div
          className="flex items-center justify-between px-5 py-4 shrink-0"
          style={{
            borderBottom: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
          }}
        >
          <div className="flex items-center gap-2">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ color: "var(--text-secondary, #666)" }}>
              <path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z" />
            </svg>
            <h2
              className="text-base font-semibold"
              style={{ color: "var(--text-primary, #1a1a1a)" }}
            >
              Templates
            </h2>
            <span
              className="text-xs font-medium px-2 py-0.5 rounded-full"
              style={{
                background: "var(--color-background-secondary, #f5f5f5)",
                color: "var(--text-secondary, #666)",
              }}
            >
              {templates.length}
            </span>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg transition-colors duration-150"
            style={{ color: "var(--text-secondary, #666)" }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4">
          {templates.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full gap-3 text-center px-6">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" style={{ color: "var(--text-tertiary, #999)", opacity: 0.5 }}>
                <path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z" />
              </svg>
              <p
                className="text-sm font-medium"
                style={{ color: "var(--text-secondary, #666)" }}
              >
                No templates yet
              </p>
              <p
                className="text-xs"
                style={{ color: "var(--text-tertiary, #999)" }}
              >
                Hover over a widget and click &quot;Save as Template&quot; to save it for reuse.
              </p>
            </div>
          ) : (
            <div className="grid gap-3">
              {templates.map((t) => (
                <TemplateCard
                  key={t.id}
                  id={t.id}
                  name={t.name}
                  description={t.description}
                  html={t.html}
                  componentType={t.component_type}
                  componentData={t.component_data}
                  dataDescription={t.data_description}
                  version={t.version}
                  onApply={handleApplyClick}
                  onDelete={SEED_IDS.has(t.id) ? undefined : handleDelete}
                />
              ))}
            </div>
          )}
        </div>

      </div>
    </>
  );
}



================================================
FILE: apps/app/src/components/template-library/seed-templates.ts
================================================
/** Pre-built templates that ship with the app */

export interface SeedTemplate {
  id: string;
  name: string;
  description: string;
  html: string;
  data_description: string;
  created_at: string;
  version: number;
}

const weatherHtml = `<style>
.weather-card {
  font-family: var(--font-sans);
  max-width: 380px;
  border-radius: var(--border-radius-xl);
  background: var(--color-background-secondary);
  border: 0.5px solid var(--color-border-tertiary);
  padding: 24px;
}
.weather-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }
.weather-city { font-size: 18px; font-weight: 600; color: var(--color-text-primary); }
.weather-date { font-size: 12px; color: var(--color-text-tertiary); margin-top: 2px; }
.weather-badge {
  font-size: 11px; font-weight: 500; padding: 3px 10px; border-radius: 999px;
  background: var(--color-background-info); color: var(--color-text-info);
}
.weather-temp { font-size: 48px; font-weight: 700; color: var(--color-text-primary); line-height: 1; }
.weather-desc { font-size: 14px; color: var(--color-text-secondary); margin-top: 4px; }
.weather-details {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px;
  margin-top: 20px; padding-top: 16px;
  border-top: 0.5px solid var(--color-border-tertiary);
}
.weather-detail-label { font-size: 11px; color: var(--color-text-tertiary); }
.weather-detail-value { font-size: 14px; font-weight: 600; color: var(--color-text-primary); margin-top: 2px; }
</style>
<div class="weather-card">
  <div class="weather-header">
    <div>
      <div class="weather-city">New York, NY</div>
      <div class="weather-date">Tuesday, March 25, 2026</div>
    </div>
    <span class="weather-badge">Partly Cloudy</span>
  </div>
  <div class="weather-temp">72°F</div>
  <div class="weather-desc">Partly cloudy with a gentle breeze from the southwest</div>
  <div class="weather-details">
    <div>
      <div class="weather-detail-label">Humidity</div>
      <div class="weather-detail-value">54%</div>
    </div>
    <div>
      <div class="weather-detail-label">Wind</div>
      <div class="weather-detail-value">8 mph SW</div>
    </div>
    <div>
      <div class="weather-detail-label">UV Index</div>
      <div class="weather-detail-value">5 (Moderate)</div>
    </div>
  </div>
</div>`;

const invoiceHtml = `<style>
.invoice-card {
  font-family: var(--font-sans);
  max-width: 420px;
  border-radius: var(--border-radius-xl);
  background: var(--color-background-secondary);
  border: 0.5px solid var(--color-border-tertiary);
  padding: 24px;
}
.invoice-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px; }
.invoice-title { font-size: 18px; font-weight: 600; color: var(--color-text-primary); }
.invoice-subtitle { font-size: 12px; color: var(--color-text-tertiary); margin-top: 2px; }
.invoice-badge {
  font-size: 11px; font-weight: 500; padding: 3px 10px; border-radius: 999px;
  background: var(--color-background-warning); color: var(--color-text-warning);
}
.invoice-amount { font-size: 36px; font-weight: 700; color: var(--color-text-primary); margin: 12px 0 4px; }
.invoice-for { font-size: 13px; color: var(--color-text-secondary); }
.invoice-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 12px;
  margin-top: 16px; padding-top: 16px;
  border-top: 0.5px solid var(--color-border-tertiary);
}
.invoice-label { font-size: 11px; color: var(--color-text-tertiary); }
.invoice-value { font-size: 14px; font-weight: 500; color: var(--color-text-primary); margin-top: 2px; }
.invoice-actions { display: flex; gap: 8px; margin-top: 20px; }
.invoice-actions button {
  flex: none; font-size: 13px; padding: 8px 18px;
  border-radius: var(--border-radius-md);
}
</style>
<div class="invoice-card">
  <div class="invoice-header">
    <div>
      <div class="invoice-title">Monthly invoice</div>
      <div class="invoice-subtitle">Starter card for a recurring client billing cycle</div>
    </div>
    <span class="invoice-badge">Draft</span>
  </div>
  <div class="invoice-amount">$2,500</div>
  <div class="invoice-for">For product design retainer and monthly support</div>
  <div class="invoice-grid">
    <div>
      <div class="invoice-label">Client</div>
      <div class="invoice-value">Northwind Labs</div>
    </div>
    <div>
      <div class="invoice-label">Billing month</div>
      <div class="invoice-value">March 2026</div>
    </div>
    <div>
      <div class="invoice-label">Invoice number</div>
      <div class="invoice-value">INV-3201</div>
    </div>
    <div>
      <div class="invoice-label">Due date</div>
      <div class="invoice-value">Apr 5, 2026</div>
    </div>
  </div>
  <div class="invoice-actions">
    <button onclick="sendPrompt('Send this invoice')">Send invoice</button>
    <button onclick="sendPrompt('Expand to full invoice')">Expand to full invoice ↗</button>
  </div>
</div>`;

const dashboardHtml = `<style>
.dash {
  font-family: var(--font-sans);
  max-width: 480px;
  border-radius: var(--border-radius-xl);
  background: var(--color-background-secondary);
  border: 0.5px solid var(--color-border-tertiary);
  padding: 24px;
}
.dash-title { font-size: 18px; font-weight: 600; color: var(--color-text-primary); margin-bottom: 4px; }
.dash-subtitle { font-size: 12px; color: var(--color-text-tertiary); margin-bottom: 20px; }
.dash-kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 20px; }
.dash-kpi {
  padding: 12px; border-radius: var(--border-radius-md);
  background: var(--color-background-primary);
  border: 0.5px solid var(--color-border-tertiary);
}
.dash-kpi-label { font-size: 11px; color: var(--color-text-tertiary); }
.dash-kpi-value { font-size: 22px; font-weight: 700; color: var(--color-text-primary); margin-top: 2px; }
.dash-kpi-change { font-size: 11px; margin-top: 2px; }
.dash-kpi-change.up { color: var(--color-text-success); }
.dash-kpi-change.down { color: var(--color-text-danger); }
.dash-chart { margin-bottom: 16px; }
.dash-chart-title { font-size: 13px; font-weight: 600; color: var(--color-text-primary); margin-bottom: 8px; }
.dash-bars { display: flex; align-items: flex-end; gap: 6px; height: 100px; }
.dash-bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 4px; }
.dash-bar {
  width: 100%; border-radius: 4px 4px 0 0;
  background: linear-gradient(180deg, rgba(99,102,241,0.7), rgba(16,185,129,0.5));
  transition: height 0.3s ease;
}
.dash-bar-label { font-size: 10px; color: var(--color-text-tertiary); }
.dash-legend { display: flex; gap: 16px; padding-top: 12px; border-top: 0.5px solid var(--color-border-tertiary); }
.dash-legend-item { display: flex; align-items: center; gap: 6px; font-size: 11px; color: var(--color-text-secondary); }
.dash-legend-dot { width: 8px; height: 8px; border-radius: 50%; }
</style>
<div class="dash">
  <div class="dash-title">Q1 2026 Performance</div>
  <div class="dash-subtitle">Revenue, users, and conversion metrics — Jan to Mar 2026</div>
  <div class="dash-kpis">
    <div class="dash-kpi">
      <div class="dash-kpi-label">Revenue</div>
      <div class="dash-kpi-value">$284k</div>
      <div class="dash-kpi-change up">+12.3% vs Q4</div>
    </div>
    <div class="dash-kpi">
      <div class="dash-kpi-label">Active Users</div>
      <div class="dash-kpi-value">18.2k</div>
      <div class="dash-kpi-change up">+8.1% vs Q4</div>
    </div>
    <div class="dash-kpi">
      <div class="dash-kpi-label">Conversion</div>
      <div class="dash-kpi-value">3.4%</div>
      <div class="dash-kpi-change down">-0.2% vs Q4</div>
    </div>
  </div>
  <div class="dash-chart">
    <div class="dash-chart-title">Monthly Revenue</div>
    <div class="dash-bars">
      <div class="dash-bar-col"><div class="dash-bar" style="height:65%"></div><div class="dash-bar-label">Jan</div></div>
      <div class="dash-bar-col"><div class="dash-bar" style="height:78%"></div><div class="dash-bar-label">Feb</div></div>
      <div class="dash-bar-col"><div class="dash-bar" style="height:100%"></div><div class="dash-bar-label">Mar</div></div>
    </div>
  </div>
  <div class="dash-legend">
    <div class="dash-legend-item"><div class="dash-legend-dot" style="background: var(--color-text-success)"></div>Above target</div>
    <div class="dash-legend-item"><div class="dash-legend-dot" style="background: var(--color-text-danger)"></div>Below target</div>
    <div class="dash-legend-item"><div class="dash-legend-dot" style="background: var(--color-text-tertiary)"></div>No change</div>
  </div>
</div>`;

export const SEED_IDS = new Set(["seed-weather-001", "seed-invoice-001", "seed-dashboard-001"]);

export const SEED_TEMPLATES: SeedTemplate[] = [
  {
    id: "seed-weather-001",
    name: "Weather",
    description: "Current weather conditions card with temperature, humidity, wind, and UV index",
    html: weatherHtml,
    data_description: "City name, date, temperature, condition, humidity, wind speed/direction, UV index",
    created_at: "2026-01-01T00:00:00.000Z",
    version: 1,
  },
  {
    id: "seed-invoice-001",
    name: "Invoice Card",
    description: "Compact invoice card with amount, client info, and action buttons",
    html: invoiceHtml,
    data_description: "Title, amount, description, client name, billing month, invoice number, due date",
    created_at: "2026-01-01T00:00:01.000Z",
    version: 1,
  },
  {
    id: "seed-dashboard-001",
    name: "Dashboard",
    description: "KPI dashboard with metrics cards and bar chart for quarterly performance",
    html: dashboardHtml,
    data_description: "Title, subtitle, KPI labels/values/changes, monthly bar chart data, legend items",
    created_at: "2026-01-01T00:00:02.000Z",
    version: 1,
  },
];



================================================
FILE: apps/app/src/components/template-library/template-card.tsx
================================================
"use client";

import { useRef, useEffect, useState } from "react";
import { THEME_CSS } from "@/components/generative-ui/widget-renderer";

const CHART_COLORS = [
  "#3b82f6", "#8b5cf6", "#ec4899", "#f59e0b",
  "#10b981", "#06b6d4", "#f97316",
];

interface TemplateCardProps {
  id: string;
  name: string;
  description: string;
  html: string;
  componentType?: string;
  componentData?: Record<string, unknown>;
  dataDescription: string;
  version: number;
  onApply: (id: string) => void;
  onDelete?: (id: string) => void;
}

/** Mini bar chart preview rendered as inline SVG */
function BarChartPreview({ data }: { data: { label: string; value: number }[] }) {
  if (!data?.length) return null;
  const max = Math.max(...data.map((d) => d.value));
  const barWidth = Math.min(40, Math.floor(280 / data.length) - 8);
  const chartWidth = data.length * (barWidth + 8);
  const chartHeight = 100;

  return (
    <svg
      viewBox={`0 0 ${chartWidth} ${chartHeight}`}
      width="100%"
      height="100%"
      preserveAspectRatio="xMidYMid meet"
      style={{ padding: 16 }}
    >
      {data.map((d, i) => {
        const h = max > 0 ? (d.value / max) * (chartHeight - 20) : 0;
        return (
          <rect
            key={i}
            x={i * (barWidth + 8)}
            y={chartHeight - h - 10}
            width={barWidth}
            height={h}
            rx={3}
            fill={CHART_COLORS[i % CHART_COLORS.length]}
          />
        );
      })}
    </svg>
  );
}

/** Mini pie chart preview rendered as inline SVG */
function PieChartPreview({ data }: { data: { label: string; value: number }[] }) {
  if (!data?.length) return null;
  const total = data.reduce((sum, d) => sum + d.value, 0);
  if (total === 0) return null;

  const cx = 60, cy = 60, r = 50;
  const cumulativeAngles = data.reduce<number[]>((acc, d) => {
    acc.push((acc[acc.length - 1] ?? 0) + d.value);
    return acc;
  }, []);
  const slices = data.map((d, i) => {
    const startAngle = ((cumulativeAngles[i] - d.value) / total) * 2 * Math.PI - Math.PI / 2;
    const endAngle = (cumulativeAngles[i] / total) * 2 * Math.PI - Math.PI / 2;
    const largeArc = d.value / total > 0.5 ? 1 : 0;
    const x1 = cx + r * Math.cos(startAngle);
    const y1 = cy + r * Math.sin(startAngle);
    const x2 = cx + r * Math.cos(endAngle);
    const y2 = cy + r * Math.sin(endAngle);
    return (
      <path
        key={i}
        d={`M${cx},${cy} L${x1},${y1} A${r},${r} 0 ${largeArc},1 ${x2},${y2} Z`}
        fill={CHART_COLORS[i % CHART_COLORS.length]}
      />
    );
  });

  return (
    <svg viewBox="0 0 120 120" width="100%" height="100%" preserveAspectRatio="xMidYMid meet">
      {slices}
    </svg>
  );
}

export function TemplateCard({
  id,
  name,
  description,
  html,
  componentType,
  componentData,
  dataDescription,
  version,
  onApply,
  onDelete,
}: TemplateCardProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [previewReady, setPreviewReady] = useState(false);

  const previewHtml = html ? `<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
${THEME_CSS}
* { box-sizing: border-box; margin: 0; }
body {
  font-family: system-ui, -apple-system, sans-serif;
  font-size: 16px;
  line-height: 1.7;
  color: var(--color-text-primary);
  background: var(--color-background-primary);
  overflow: hidden;
}
</style></head><body><div id="content">${html}</div></body></html>` : "";

  useEffect(() => {
    if (!iframeRef.current || !previewHtml) return;
    iframeRef.current.srcdoc = previewHtml;
  }, [previewHtml]);

  // Determine chart data for mini preview
  const chartData = componentData?.data as { label: string; value: number }[] | undefined;
  const isBarChart = componentType === "barChart";
  const isPieChart = componentType === "pieChart";
  const isChart = isBarChart || isPieChart;

  return (
    <div
      className="rounded-xl overflow-hidden flex flex-col"
      style={{
        border: "1px solid var(--color-border-glass, rgba(0,0,0,0.1))",
        background: "var(--surface-primary, #fff)",
      }}
    >
      {/* Preview */}
      <div
        className="relative overflow-hidden"
        style={{ height: 140, background: "var(--color-background-secondary, #f7f6f3)" }}
      >
        {isChart && chartData ? (
          <div className="flex items-center justify-center h-full">
            {isBarChart && <BarChartPreview data={chartData} />}
            {isPieChart && <PieChartPreview data={chartData} />}
          </div>
        ) : html ? (
          <iframe
            ref={iframeRef}
            sandbox="allow-scripts"
            onLoad={() => setPreviewReady(true)}
            className="border-0 w-[300%] h-[300%] origin-top-left"
            style={{
              transform: "scale(0.333)",
              pointerEvents: "none",
              opacity: previewReady ? 1 : 0,
              transition: "opacity 300ms",
            }}
            title={`Preview: ${name}`}
          />
        ) : (
          <div className="flex items-center justify-center h-full">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" style={{ color: "var(--text-tertiary, #999)", opacity: 0.5 }}>
              <rect x="3" y="3" width="18" height="18" rx="2" />
              <path d="M3 9h18" />
              <path d="M9 21V9" />
            </svg>
          </div>
        )}
        {/* Version badge */}
        <span
          className="absolute top-2 right-2 text-[10px] font-semibold px-1.5 py-0.5 rounded-full"
          style={{
            background: "var(--color-background-info, #E6F1FB)",
            color: "var(--color-text-info, #185FA5)",
          }}
        >
          v{version}
        </span>
      </div>

      {/* Info */}
      <div className="flex flex-col gap-1 p-3 flex-1">
        <h3
          className="text-sm font-semibold truncate"
          style={{ color: "var(--text-primary, #1a1a1a)" }}
        >
          {name}
        </h3>
        <p
          className="text-xs line-clamp-2"
          style={{ color: "var(--text-secondary, #666)" }}
        >
          {description}
        </p>
        {dataDescription && (
          <p
            className="text-[10px] mt-1 truncate"
            style={{ color: "var(--text-tertiary, #999)" }}
          >
            Data: {dataDescription}
          </p>
        )}
      </div>

      {/* Actions */}
      <div className="flex gap-2 p-3 pt-0">
        <button
          onClick={() => onApply(id)}
          className="flex-1 text-xs font-medium py-1.5 rounded-lg transition-all duration-150 hover:scale-[1.02] text-white"
          style={{
            background: "linear-gradient(135deg, var(--color-lilac-dark, #6366f1), var(--color-mint-dark, #10b981))",
          }}
        >
          Apply
        </button>
        {onDelete && (
          <button
            onClick={() => onDelete(id)}
            className="text-xs px-3 py-1.5 rounded-lg transition-colors duration-150"
            style={{
              border: "1px solid var(--color-border-tertiary, rgba(0,0,0,0.1))",
              color: "var(--color-text-danger, #A32D2D)",
            }}
          >
            Delete
          </button>
        )}
      </div>
    </div>
  );
}



================================================
FILE: apps/app/src/components/template-library/template-chip.tsx
================================================
"use client";

import { useSyncExternalStore, useEffect, useCallback } from "react";
import { createPortal } from "react-dom";
import { useAgent } from "@copilotkit/react-core/v2";

/**
 * Manages the DOM element used as the portal container for the template chip.
 * Uses a subscribe/getSnapshot pattern compatible with useSyncExternalStore
 * to avoid setState-in-effect and ref-during-render lint violations.
 *
 * COUPLING NOTE: This depends on CopilotKit's internal DOM structure —
 * specifically that `[data-testid="copilot-chat-textarea"]` exists and sits inside
 * a parent column div. If CopilotKit changes this structure, the chip falls back
 * to rendering inline instead of portaling into the textarea.
 */
let chipContainer: HTMLElement | null = null;
const listeners = new Set<() => void>();

function getChipContainer() {
  return chipContainer;
}

function subscribeChipContainer(cb: () => void) {
  listeners.add(cb);
  return () => { listeners.delete(cb); };
}

function ensureChipContainer(active: boolean) {
  if (!active) {
    if (chipContainer) {
      chipContainer.remove();
      chipContainer = null;
      listeners.forEach((cb) => cb());
    }
    return;
  }

  if (chipContainer) return;

  const textarea = document.querySelector<HTMLElement>(
    '[data-testid="copilot-chat-textarea"]'
  );
  const textareaColumn = textarea?.parentElement;
  if (!textareaColumn) return;

  let el = textareaColumn.querySelector<HTMLElement>("[data-template-chip]");
  if (!el) {
    el = document.createElement("div");
    el.setAttribute("data-template-chip", "");
    el.style.cssText = "display: flex; padding: 4px 0 0 0;";
    textareaColumn.insertBefore(el, textarea);
  }
  chipContainer = el;
  listeners.forEach((cb) => cb());
}

export function TemplateChip() {
  const { agent } = useAgent();
  const pending = agent.state?.pending_template as
    | { id: string; name: string }
    | null
    | undefined;

  const container = useSyncExternalStore(subscribeChipContainer, getChipContainer, () => null);

  useEffect(() => {
    ensureChipContainer(!!pending?.name);
  }, [pending?.name]);

  // Clean up DOM node on unmount
  useEffect(() => {
    return () => {
      ensureChipContainer(false);
    };
  }, []);

  const handleDismiss = useCallback(() => {
    agent.setState({ ...agent.state, pending_template: null });
  }, [agent]);

  if (!pending?.name) return null;

  const chipContent = (
    <div
      className="inline-flex items-center gap-1.5 pl-2 pr-1 py-0.5 rounded-md text-xs font-medium select-none"
      style={{
        background:
          "linear-gradient(135deg, rgba(99,102,241,0.12), rgba(16,185,129,0.12))",
        border: "1px solid rgba(99,102,241,0.22)",
        color: "var(--copilot-kit-contrast-color, #1a1a1a)",
        animation: "chipIn 0.15s ease-out",
      }}
    >
      <svg
        width="11"
        height="11"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        style={{ opacity: 0.55, flexShrink: 0 }}
      >
        <path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z" />
      </svg>
      <span className="max-w-[140px] truncate" style={{ lineHeight: "16px" }}>
        {pending.name}
      </span>
      <button
        onClick={handleDismiss}
        className="p-0.5 rounded transition-colors duration-100 hover:bg-black/10 dark:hover:bg-white/10"
        style={{ lineHeight: 0 }}
        aria-label="Remove template"
        type="button"
      >
        <svg
          width="11"
          height="11"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M18 6 6 18" />
          <path d="m6 6 12 12" />
        </svg>
      </button>
    </div>
  );

  // Fallback: render inline when CopilotKit DOM structure isn't available
  if (!container) return chipContent;

  return createPortal(chipContent, container);
}



================================================
FILE: apps/app/src/hooks/index.ts
================================================
export * from "./use-example-suggestions";
export * from "./use-generative-ui-examples";
export * from "./use-theme";



================================================
FILE: apps/app/src/hooks/use-example-suggestions.tsx
================================================
import { useConfigureSuggestions } from "@copilotkit/react-core/v2";

export const useExampleSuggestions = () => {
  useConfigureSuggestions({
    suggestions: [
      { title: "Visualize a car axle", message: "Visualize how a car axle works" },
      { title: "3D Plane Controls", message: "Create a 3D plane in Three.js to explain how pitch, roll, and yaw work with buttons that animate on hover." },
      { title: "Cool 3D sphere", message: "Create a 3D animation of a sphere turning into an icosahedron when the mouse is on it and back to a sphere when it's not on the icosahedron, make it cool." },
    ],
    available: "always", // Optional: when to show suggestions
  });
}



================================================
FILE: apps/app/src/hooks/use-generative-ui-examples.tsx
================================================
import { z } from "zod";
import { useTheme } from "@/hooks/use-theme";

// CopiotKit imports
import {
  useComponent,
  useFrontendTool,
  useHumanInTheLoop,
  useDefaultRenderTool,
  useRenderTool,
} from "@copilotkit/react-core/v2";

// Generative UI imports
import { PieChart, PieChartProps } from "@/components/generative-ui/charts/pie-chart";
import { BarChart, BarChartProps } from "@/components/generative-ui/charts/bar-chart";
import { WidgetRenderer, WidgetRendererProps } from "@/components/generative-ui/widget-renderer";
import { MeetingTimePicker } from "@/components/generative-ui/meeting-time-picker";
import { ToolReasoning } from "@/components/tool-rendering";
import { PlanCard } from "@/components/generative-ui/plan-card";

export const useGenerativeUIExamples = () => {
  const { theme, setTheme } = useTheme();

  // ------------------
  // 🪁 Frontend Tools: https://docs.copilotkit.ai/langgraph/frontend-actions
  // ------------------
  useFrontendTool({
    name: "toggleTheme",
    description: "Frontend tool for toggling the theme of the app.",
    parameters: z.object({}),
    handler: async () => {
      setTheme(theme === "dark" ? "light" : "dark")
    },
  }, [theme, setTheme]);

  // --------------------------
  // 🪁 Frontend Generative UI: https://docs.copilotkit.ai/langgraph/generative-ui/frontend-tools
  // --------------------------
  useComponent({
    name: "pieChart",
    description: "Controlled Generative UI that displays data as a pie chart.",
    parameters: PieChartProps,
    render: PieChart,
  });

  useComponent({
    name: "barChart",
    description: "Controlled Generative UI that displays data as a bar chart.",
    parameters: BarChartProps,
    render: BarChart,
  });

  // --------------------------
  // 🪁 Widget Renderer: Sandboxed HTML/SVG visualizations
  // --------------------------
  useComponent({
    name: "widgetRenderer",
    description:
      "Renders interactive HTML/SVG visualizations in a sandboxed iframe. " +
      "Use for algorithm visualizations, diagrams, interactive widgets, " +
      "simulations, math plots, and any visual explanation.",
    parameters: WidgetRendererProps,
    render: WidgetRenderer,
  });

  // --------------------------
  // 🪁 Plan Visualization: Custom rendering for the planning step
  // --------------------------
  const PlanVisualizationParams = z.object({
    approach: z.string(),
    technology: z.string(),
    key_elements: z.array(z.string()),
  });
  useRenderTool({
    name: "plan_visualization",
    parameters: PlanVisualizationParams,
    render: ({ status, parameters }) => {
      const { key_elements: keyElements, ...rest } = parameters;
      return <PlanCard status={status} keyElements={keyElements} {...rest} />;
    },
  });

  // --------------------------
  // 🪁 Default Tool Rendering: https://docs.copilotkit.ai/langgraph/generative-ui/backend-tools
  // --------------------------
  const ignoredTools = ["generate_form"]
  useDefaultRenderTool({
    render: ({ name, status, parameters }) => {
      if(ignoredTools.includes(name)) return <></>;
      return <ToolReasoning name={name} status={status} args={parameters} />;
    },
  });

  // -------------------------------------
  // 🪁 Frontend-tools - Human-in-the-loop: https://docs.copilotkit.ai/langgraph/human-in-the-loop/frontend-tool-based
  // -------------------------------------
  useHumanInTheLoop({
    name: "scheduleTime",
    description: "Use human-in-the-loop to schedule a meeting with the user.",
    parameters: z.object({
      reasonForScheduling: z.string().describe("Reason for scheduling, very brief - 5 words."),
      meetingDuration: z.number().describe("Duration of the meeting in minutes"),
    }),
    render: ({ respond, status, args }) => {
      return <MeetingTimePicker status={status} respond={respond} {...args} />;
    },
  });
};



================================================
FILE: apps/app/src/hooks/use-theme.tsx
================================================
"use client";

import { createContext, useContext, useEffect, useState } from "react";

type Theme = "dark" | "light" | "system";

const ThemeContext = createContext<{ theme: Theme; setTheme: (t: Theme) => void }>({
  theme: "system",
  setTheme: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<Theme>("system");

  useEffect(() => {
    const root = document.documentElement;
    root.classList.remove("light", "dark");

    if (theme === "system") {
      const mq = window.matchMedia("(prefers-color-scheme: dark)");
      const apply = () => {
        root.classList.remove("light", "dark");
        root.classList.add(mq.matches ? "dark" : "light");
      };
      apply();
      mq.addEventListener("change", apply);
      return () => mq.removeEventListener("change", apply);
    }

    root.classList.add(theme);
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export const useTheme = () => useContext(ThemeContext);



================================================
FILE: apps/app/src/lib/a2ui-theme.css
================================================
:root {
  --n-100: #ffffff;
  --n-99: #fcfcfc;
  --n-98: #f9f9f9;
  --n-95: #f1f1f1;
  --n-90: #e2e2e2;
  --n-80: #c6c6c6;
  --n-70: #ababab;
  --n-60: #919191;
  --n-50: #777777;
  --n-40: #5e5e5e;
  --n-35: #525252;
  --n-30: #474747;
  --n-25: #3b3b3b;
  --n-20: #303030;
  --n-15: #262626;
  --n-10: #1b1b1b;
  --n-5: #111111;
  --n-0: #000000;

  --p-100: #ffffff;
  --p-99: #fffbff;
  --p-98: #fcf8ff;
  --p-95: #f2efff;
  --p-90: #e1e0ff;
  --p-80: #c0c1ff;
  --p-70: #a0a3ff;
  --p-60: #8487ea;
  --p-50: #6a6dcd;
  --p-40: #5154b3;
  --p-35: #4447a6;
  --p-30: #383b99;
  --p-25: #2c2e8d;
  --p-20: #202182;
  --p-15: #131178;
  --p-10: #06006c;
  --p-5: #03004d;
  --p-0: #000000;

  --s-100: #ffffff;
  --s-99: #fffbff;
  --s-98: #fcf8ff;
  --s-95: #f2efff;
  --s-90: #e2e0f9;
  --s-80: #c6c4dd;
  --s-70: #aaa9c1;
  --s-60: #8f8fa5;
  --s-50: #75758b;
  --s-40: #5d5c72;
  --s-35: #515165;
  --s-30: #454559;
  --s-25: #393a4d;
  --s-20: #2e2f42;
  --s-15: #242437;
  --s-10: #191a2c;
  --s-5: #0f0f21;
  --s-0: #000000;

  --t-100: #ffffff;
  --t-99: #fffbff;
  --t-98: #fff8f9;
  --t-95: #ffecf4;
  --t-90: #ffd8ec;
  --t-80: #e9b9d3;
  --t-70: #cc9eb8;
  --t-60: #af849d;
  --t-50: #946b83;
  --t-40: #79536a;
  --t-35: #6c475d;
  --t-30: #5f3c51;
  --t-25: #523146;
  --t-20: #46263a;
  --t-15: #3a1b2f;
  --t-10: #2e1125;
  --t-5: #22071a;
  --t-0: #000000;

  --nv-100: #ffffff;
  --nv-99: #fffbff;
  --nv-98: #fcf8ff;
  --nv-95: #f2effa;
  --nv-90: #e4e1ec;
  --nv-80: #c8c5d0;
  --nv-70: #acaab4;
  --nv-60: #918f9a;
  --nv-50: #777680;
  --nv-40: #5e5d67;
  --nv-35: #52515b;
  --nv-30: #46464f;
  --nv-25: #3b3b43;
  --nv-20: #303038;
  --nv-15: #25252d;
  --nv-10: #1b1b23;
  --nv-5: #101018;
  --nv-0: #000000;

  --e-100: #ffffff;
  --e-99: #fffbff;
  --e-98: #fff8f7;
  --e-95: #ffedea;
  --e-90: #ffdad6;
  --e-80: #ffb4ab;
  --e-70: #ff897d;
  --e-60: #ff5449;
  --e-50: #de3730;
  --e-40: #ba1a1a;
  --e-35: #a80710;
  --e-30: #93000a;
  --e-25: #7e0007;
  --e-20: #690005;
  --e-15: #540003;
  --e-10: #410002;
  --e-5: #2d0001;
  --e-0: #000000;

  --primary: #137fec;
  --text-color: #fff;
  --background-light: #f6f7f8;
  --background-dark: #101922;
  --border-color: oklch(from var(--background-light) l c h / calc(alpha * 0.15));
  --elevated-background-light: oklch(
    from var(--background-light) l c h / calc(alpha * 0.05)
  );
  --bb-grid-size: 4px;
  --bb-grid-size-2: calc(var(--bb-grid-size) * 2);
  --bb-grid-size-3: calc(var(--bb-grid-size) * 3);
  --bb-grid-size-4: calc(var(--bb-grid-size) * 4);
  --bb-grid-size-5: calc(var(--bb-grid-size) * 5);
  --bb-grid-size-6: calc(var(--bb-grid-size) * 6);
  --bb-grid-size-7: calc(var(--bb-grid-size) * 7);
  --bb-grid-size-8: calc(var(--bb-grid-size) * 8);
  --bb-grid-size-9: calc(var(--bb-grid-size) * 9);
  --bb-grid-size-10: calc(var(--bb-grid-size) * 10);
  --bb-grid-size-11: calc(var(--bb-grid-size) * 11);
  --bb-grid-size-12: calc(var(--bb-grid-size) * 12);
  --bb-grid-size-13: calc(var(--bb-grid-size) * 13);
  --bb-grid-size-14: calc(var(--bb-grid-size) * 14);
  --bb-grid-size-15: calc(var(--bb-grid-size) * 15);
  --bb-grid-size-16: calc(var(--bb-grid-size) * 16);
}

* {
  box-sizing: border-box;
}

html,
body {
  --font-family: "Google Sans", "Helvetica Neue", Helvetica, Arial, sans-serif;
  --font-family-flex: "Google Sans Flex", "Helvetica Neue", Helvetica, Arial,
    sans-serif;
  --font-family-mono: "Google Sans Code", "Helvetica Neue", Helvetica, Arial,
    sans-serif;

  background: var(--background-light);
  font-family: var(--font-family);
  margin: 0;
  padding: 0;
  width: 100svw;
  height: 100svh;
}



================================================
FILE: apps/mcp/README.md
================================================
# OpenGenerativeUI MCP Server

A standalone, independently deployable [Model Context Protocol](https://modelcontextprotocol.io) server that exposes OpenGenerativeUI's design system, skills, and document renderer to any MCP-compatible client.

## Features

- **Design System Tool** — `assemble_document` wraps HTML fragments with OpenGenerativeUI's complete CSS design system and bridge JavaScript
- **Skill Resources** — Browse and read skill instruction documents via `skills://list` and `skills://{name}`
- **Prompt Templates** — Pre-composed prompts for common visualization tasks: `create_widget`, `create_svg_diagram`, `create_visualization`
- **Standalone** — No dependencies on other packages; can be deployed independently
- **Configurable** — Environment variables for port, CORS origins, skills directory, and logging

## Quick Start

### Prerequisites
- Node.js >= 18
- pnpm or npm

### Installation

```bash
# Navigate to the MCP package
cd apps/mcp

# Install dependencies
pnpm install

# Start the development server
pnpm dev
# → MCP server running on http://localhost:3100/mcp

# Health check
curl http://localhost:3100/health
# → {"status":"ok"}
```

### Build for Production

```bash
pnpm build
pnpm start
```

## Configuration

Create a `.env` file in the package root (copy from `.env.example`):

```bash
# Server port (default: 3100)
MCP_PORT=3100

# CORS origins, comma-separated (default: * for development)
ALLOWED_ORIGINS=*

# Skills directory path (default: ./skills)
SKILLS_DIR=./skills

# Log level (default: info)
LOG_LEVEL=info
```

## Usage

### Claude Desktop (stdio)

Claude Desktop uses stdio transport. Build first, then add to your `claude_desktop_config.json`:

```bash
pnpm build
```

```json
{
  "mcpServers": {
    "open-generative-ui": {
      "command": "node",
      "args": ["dist/stdio.js"],
      "cwd": "/absolute/path/to/apps/mcp"
    }
  }
}
```

For development, you can use `tsx` directly:

```json
{
  "mcpServers": {
    "open-generative-ui": {
      "command": "npx",
      "args": ["tsx", "src/stdio.ts"],
      "cwd": "/absolute/path/to/apps/mcp"
    }
  }
}
```

### Claude Code (HTTP)

Add to `.mcp.json`:

```json
{
  "openGenerativeUI": {
    "url": "http://localhost:3100/mcp"
  }
}
```

Then start the HTTP server with `pnpm dev`.

### Any MCP Client

- **stdio**: Run `node dist/stdio.js` (or `pnpm start:stdio`)
- **HTTP**: Connect to `http://localhost:3100/mcp` (start with `pnpm dev` or `pnpm start`)

## API Reference

### Tool: `assemble_document`

Wraps an HTML fragment with the complete OpenGenerativeUI design system.

**Input:**
```typescript
{
  title: string;       // Short title, e.g., "Binary Search Visualization"
  description: string; // One-sentence explanation
  html: string;        // Self-contained HTML fragment (inline <style> and <script> OK)
}
```

**Output:**
```typescript
{
  content: [{
    type: "text",
    text: string  // Complete HTML document, ready to render in iframe
  }]
}
```

**Example:**
```javascript
const result = await client.callTool("assemble_document", {
  title: "Interactive Algorithm Visualizer",
  description: "Step-by-step visualization of the quicksort algorithm",
  html: `
    <div id="viz">
      <p>Click to start visualization</p>
      <script>
        // Your visualization code here
      </script>
    </div>
  `
});

// result.content[0].text is a complete HTML document
// Render in: <iframe sandbox="allow-scripts allow-same-origin" srcdoc={result.content[0].text} />
```

### Resource: `skills://list`

Returns a JSON array of available skill names.

**Example:**
```bash
curl -X POST http://localhost:3100/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "resources/read",
    "params": { "uri": "skills://list" }
  }'
```

### Resource: `skills://{name}`

Retrieve the full text content of a specific skill.

Available skills:
- `master-agent-playbook` — When and how to create interactive HTML widgets
- `svg-diagram-skill` — SVG diagram templates and patterns
- `agent-skills-vol2` — Advanced visualizations, dashboards, simulations

**Example:**
```bash
curl -X POST http://localhost:3100/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "resources/read",
    "params": { "uri": "skills://master-agent-playbook" }
  }'
```

### Prompts

#### `create_widget`
Instructions for creating interactive HTML widgets.

#### `create_svg_diagram`
Instructions for creating inline SVG diagrams with canonical templates.

#### `create_visualization`
Advanced visualization instructions: dashboards, simulations, UI mockups.

## Deployment

### Docker

```bash
# Build image
docker build -t open-generative-ui-mcp .

# Run container
docker run -p 3100:3100 open-generative-ui-mcp

# With custom port and CORS
docker run \
  -p 3100:3100 \
  -e MCP_PORT=3100 \
  -e ALLOWED_ORIGINS="http://localhost:3000,https://myapp.com" \
  open-generative-ui-mcp
```

### Node.js

```bash
# Install globally or locally
npm install -g open-generative-ui-mcp

# Run
MCP_PORT=3100 ALLOWED_ORIGINS="*" open-generative-ui-mcp

# Or with node
node dist/index.js
```

### Cloud Deployment

The server is a standard Node.js application and can be deployed to:
- **Heroku**: `Procfile: web: node dist/index.js`
- **Railway**: Connect the repo, select Node.js, set `start` script
- **Vercel**: Use serverless function (requires adapter)
- **AWS Lambda**: Package with Node.js runtime
- **Google Cloud Run**: Use Dockerfile

## Development

### Project Structure

```
apps/mcp/
├── package.json         # Standalone package definition
├── tsconfig.json        # TypeScript config
├── .env.example         # Configuration template
├── Dockerfile           # Container definition
├── skills/              # Skill instruction files (copied from source)
└── src/
    ├── index.ts         # HTTP server entry point (Hono)
    ├── stdio.ts         # stdio transport entry point (Claude Desktop)
    ├── server.ts        # MCP server construction (shared)
    ├── skills.ts        # Skill file loader
    └── renderer.ts      # Design system CSS + assembleDocument
```

### Extending Skills

Add new skill files to `skills/` directory as `.txt` files. They'll automatically be available as resources and can be used in prompts.

### Modifying the Design System

Edit `src/renderer.ts` to update:
- `THEME_CSS` — Theme colors and variables
- `SVG_CLASSES_CSS` — Pre-built SVG helper classes
- `FORM_STYLES_CSS` — Form element styling
- `BRIDGE_JS` — Communication bridge between iframe and parent

## License

MIT

## Support

For issues, feature requests, or questions, visit the [OpenGenerativeUI repository](https://github.com/CopilotKit/OpenGenerativeUI).

## Contributing

This is a standalone deployment package. To contribute improvements:

1. Fork the main [OpenGenerativeUI repository](https://github.com/CopilotKit/OpenGenerativeUI)
2. Make changes to `apps/mcp/` (or the source files it's forked from)
3. Submit a pull request

When updating skills or the design system in the main repo, the MCP package should be updated accordingly.



================================================
FILE: apps/mcp/Dockerfile
================================================
# Multi-stage build for production
FROM node:20-alpine AS builder

WORKDIR /app

# Install build dependencies
RUN apk add --no-cache python3 make g++

# Copy package files
COPY package.json pnpm-lock.yaml ./

# Install pnpm
RUN npm install -g pnpm@9

# Install dependencies
RUN pnpm install --frozen-lockfile

# Copy source
COPY tsconfig.json ./
COPY src ./src
COPY skills ./skills

# Build
RUN pnpm build

# Production image
FROM node:20-alpine

WORKDIR /app

# Install dumb-init for proper signal handling
RUN apk add --no-cache dumb-init

# Copy built application from builder
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/skills ./skills
COPY --from=builder /app/node_modules ./node_modules
COPY package.json ./

# Non-root user
RUN addgroup -g 1001 -S nodejs && \
    adduser -S nodejs -u 1001

USER nodejs

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://localhost:${MCP_PORT:-3100}/health || exit 1

EXPOSE 3100

ENTRYPOINT ["/sbin/dumb-init", "--"]
CMD ["node", "dist/index.js"]



================================================
FILE: apps/mcp/package.json
================================================
{
  "name": "open-generative-ui-mcp",
  "version": "0.1.0",
  "description": "Standalone MCP server for OpenGenerativeUI design system and skills",
  "type": "module",
  "main": "dist/index.js",
  "scripts": {
    "dev": "tsx watch src/index.ts",
    "dev:stdio": "tsx src/stdio.ts",
    "build": "tsc",
    "start": "node dist/index.js",
    "start:stdio": "node dist/stdio.js",
    "lint": "tsc --noEmit"
  },
  "keywords": ["mcp", "model-context-protocol", "generative-ui", "design-system"],
  "author": "CopilotKit",
  "license": "MIT",
  "dependencies": {
    "@hono/node-server": "^1",
    "@modelcontextprotocol/sdk": "^1.25.3",
    "hono": "^4",
    "zod": "^3.23"
  },
  "devDependencies": {
    "@types/node": "^20",
    "tsx": "^4",
    "typescript": "^5"
  },
  "engines": {
    "node": ">=18"
  }
}



================================================
FILE: apps/mcp/tsconfig.json
================================================
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "NodeNext",
    "moduleResolution": "NodeNext",
    "outDir": "dist",
    "strict": true,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "resolveJsonModule": true
  },
  "include": ["src/**/*.ts"]
}



================================================
FILE: apps/mcp/.dockerignore
================================================
node_modules/
npm-debug.log
.git
.gitignore
README.md
.env.example
.DS_Store
dist/
.turbo/



================================================
FILE: apps/mcp/.env.example
================================================
# Server Configuration
MCP_PORT=3100
NODE_ENV=development

# CORS (comma-separated origins, default: * for development)
ALLOWED_ORIGINS=*

# Skills directory (default: ./skills relative to package root)
SKILLS_DIR=./skills

# Logging
LOG_LEVEL=info



================================================
FILE: apps/mcp/skills/agent-skills-vol2.txt
================================================
# Agent Visualization Skills — Volume 2: Advanced Techniques

Prerequisite: Volume 1 (SVG diagrams, basic interactive widgets, Chart.js, Mermaid).
This volume covers: UI mockups, dashboards, advanced interactivity, generative art,
simulations, math visualizations, and the design system that ties everything together.

---

## Part 1: The Design System

Every visual you produce should feel native to the host interface — not like
an embedded iframe from somewhere else. These rules apply to ALL output types.

### CSS Variables (Auto Light/Dark Mode)

```css
/* Backgrounds */
--color-background-primary    /* white in light, near-black in dark */
--color-background-secondary  /* surface cards */
--color-background-tertiary   /* page background */
--color-background-info       /* blue tint */
--color-background-danger     /* red tint */
--color-background-success    /* green tint */
--color-background-warning    /* amber tint */

/* Text */
--color-text-primary          /* main text */
--color-text-secondary        /* muted / labels */
--color-text-tertiary         /* hints / placeholders */
--color-text-info / -danger / -success / -warning

/* Borders */
--color-border-tertiary       /* default: 0.15 alpha */
--color-border-secondary      /* hover: 0.3 alpha */
--color-border-primary        /* active: 0.4 alpha */

/* Typography */
--font-sans                   /* default body font */
--font-serif                  /* editorial / blockquote only */
--font-mono                   /* code */

/* Layout */
--border-radius-md            /* 8px - most elements */
--border-radius-lg            /* 12px - cards */
--border-radius-xl            /* 16px - large containers */
```

**Critical rule**: Never hardcode colors like `#333` or `#fff` in HTML.
They break in the opposite mode. Always use CSS variables.

### Typography Rules
- h1 = 22px, h2 = 18px, h3 = 16px — all font-weight: 500
- Body = 16px, weight 400, line-height: 1.7
- Only two weights: 400 (regular) and 500 (medium). Never 600 or 700.
- Sentence case everywhere. Never Title Case or ALL CAPS.
- No mid-sentence bolding. Use `code style` for entity/class/function names.
- No font-size below 11px anywhere.

### Component Tokens
- Borders: `0.5px solid var(--color-border-tertiary)`
- Cards: `background: var(--color-background-primary)`,
  `border: 0.5px solid var(--color-border-tertiary)`,
  `border-radius: var(--border-radius-lg)`, `padding: 1rem 1.25rem`
- No gradients, drop shadows, blur, glow, or neon effects
- No emoji — use CSS shapes or SVG paths for icons
- Background of outer container is always transparent

### Number Formatting
Always round displayed numbers. JavaScript float math leaks artifacts:
`0.1 + 0.2 = 0.30000000000000004`. Every number on screen must go through
`Math.round()`, `.toFixed(n)`, or `Intl.NumberFormat`.

---

## Part 2: UI Mockups

For when the user asks you to design or prototype a UI.

### When to Use
- "Design a settings page for..."
- "Mock up a dashboard"
- "What should this form look like?"
- "Show me a card layout for..."
- Prototyping before building

### Presentation Rules

**Contained mockups** (mobile screens, modals, chat threads, single cards):
Wrap in a background surface so they don't float naked:
```html
<div style="background: var(--color-background-secondary);
            border-radius: var(--border-radius-lg);
            padding: 2rem; display: flex; justify-content: center;">
  <!-- Your mockup inside -->
</div>
```

**Full-width mockups** (dashboards, settings pages, data tables):
No wrapper needed — they naturally fill the viewport.

### Metric Cards (for dashboards)
```html
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px; margin-bottom: 1.5rem;">

  <div style="background: var(--color-background-secondary);
              border-radius: var(--border-radius-md); padding: 1rem;">
    <div style="font-size: 13px; color: var(--color-text-secondary);
                margin-bottom: 4px;">Total revenue</div>
    <div style="font-size: 24px; font-weight: 500;">$142,800</div>
  </div>

  <div style="background: var(--color-background-secondary);
              border-radius: var(--border-radius-md); padding: 1rem;">
    <div style="font-size: 13px; color: var(--color-text-secondary);
                margin-bottom: 4px;">Active users</div>
    <div style="font-size: 24px; font-weight: 500;">8,421</div>
  </div>

</div>
```

### Contact / Data Record Card
```html
<div style="background: var(--color-background-primary);
            border-radius: var(--border-radius-lg);
            border: 0.5px solid var(--color-border-tertiary);
            padding: 1rem 1.25rem;">

  <div style="display: flex; align-items: center; gap: 12px;
              margin-bottom: 16px;">
    <!-- Avatar circle with initials -->
    <div style="width: 44px; height: 44px; border-radius: 50%;
                background: var(--color-background-info);
                display: flex; align-items: center; justify-content: center;
                font-weight: 500; font-size: 14px;
                color: var(--color-text-info);">JD</div>
    <div>
      <p style="font-weight: 500; font-size: 15px; margin: 0;">Jane Doe</p>
      <p style="font-size: 13px; color: var(--color-text-secondary);
                margin: 0;">Lead Engineer</p>
    </div>
  </div>

  <div style="border-top: 0.5px solid var(--color-border-tertiary);
              padding-top: 12px;">
    <table style="width: 100%; font-size: 13px;">
      <tr>
        <td style="color: var(--color-text-secondary); padding: 4px 0;">
          Email</td>
        <td style="text-align: right; padding: 4px 0;
                   color: var(--color-text-info);">jane@company.com</td>
      </tr>
    </table>
  </div>
</div>
```

### Badges and Status Pills
```html
<!-- Status badge -->
<span style="display: inline-block; font-size: 12px; padding: 4px 12px;
             border-radius: var(--border-radius-md);
             background: var(--color-background-success);
             color: var(--color-text-success);">Active</span>

<!-- Featured accent (the ONLY case where 2px border is allowed) -->
<div style="border: 2px solid var(--color-border-info);
            border-radius: var(--border-radius-lg);
            padding: 1rem 1.25rem;">
  <span style="font-size: 12px; padding: 4px 12px;
               border-radius: var(--border-radius-md);
               background: var(--color-background-info);
               color: var(--color-text-info);">Most popular</span>
</div>
```

### Form Elements
Inputs, selects, textareas, buttons, and range sliders are pre-styled
in the host environment. Write bare tags — they inherit correct styling:
- Text inputs: 36px height, hover/focus states built in
- Range sliders: 4px track + 18px thumb
- Buttons: transparent bg, 0.5px border, hover/active states

**Never use `<form>` tags.** Use `onClick` / `onChange` handlers directly.

### Comparison Cards
For "help me choose between X and Y":
```html
<div style="display: grid; grid-template-columns:
            repeat(auto-fit, minmax(160px, 1fr)); gap: 12px;">

  <div style="background: var(--color-background-primary);
              border: 0.5px solid var(--color-border-tertiary);
              border-radius: var(--border-radius-lg);
              padding: 1rem 1.25rem;">
    <h3 style="font-size: 16px; font-weight: 500; margin: 0 0 8px;">
      Option A</h3>
    <p style="font-size: 13px; color: var(--color-text-secondary);
              margin: 0;">Description here</p>
  </div>

  <!-- Repeat for Option B, C... -->
</div>
```

---

## Part 3: Advanced Interactive Widgets

### Simulations and Physics
For teaching physics, algorithms, or systems behavior with real-time updates.

**Pattern: Animation Loop with Controls**
```html
<style>
  .sim-controls {
    display: flex; align-items: center; gap: 16px;
    margin: 12px 0; font-size: 13px;
    color: var(--color-text-secondary);
  }
</style>

<canvas id="sim" style="width: 100%; height: 300px;
        border-radius: var(--border-radius-md);
        background: var(--color-background-secondary);"></canvas>

<div class="sim-controls">
  <button onclick="toggleSim()">Play / Pause</button>
  <label>Speed
    <input type="range" min="1" max="10" value="5" id="speed"
           oninput="simSpeed=+this.value">
  </label>
  <button onclick="resetSim()">Reset</button>
</div>

<script>
const canvas = document.getElementById('sim');
const ctx = canvas.getContext('2d');
let running = true, simSpeed = 5, animId;

function resizeCanvas() {
  canvas.width = canvas.offsetWidth;
  canvas.height = canvas.offsetHeight;
}
resizeCanvas();

// State
let particles = [];
function init() {
  particles = Array.from({length: 50}, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vx: (Math.random() - 0.5) * 2,
    vy: (Math.random() - 0.5) * 2
  }));
}

function step() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (const p of particles) {
    p.x += p.vx * simSpeed * 0.2;
    p.y += p.vy * simSpeed * 0.2;
    if (p.x < 0 || p.x > canvas.width) p.vx *= -1;
    if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
    ctx.beginPath();
    ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
    ctx.fillStyle = '#534AB7';
    ctx.fill();
  }
  if (running) animId = requestAnimationFrame(step);
}

function toggleSim() { running = !running; if (running) step(); }
function resetSim() { init(); if (!running) { running = true; step(); } }

init();
step();
</script>
```

### Math Visualizations
For plotting functions, showing geometric relationships, or exploring equations.

**Pattern: Function Plotter with SVG**
```html
<svg id="plot" width="100%" viewBox="0 0 680 400">
  <!-- Grid -->
  <line x1="60" y1="200" x2="640" y2="200"
        stroke="var(--color-border-tertiary)" stroke-width="0.5"/>
  <line x1="340" y1="20" x2="340" y2="380"
        stroke="var(--color-border-tertiary)" stroke-width="0.5"/>
  <!-- Axes labels -->
  <text x="645" y="196" font-size="12"
        fill="var(--color-text-tertiary)">x</text>
  <text x="345" y="16" font-size="12"
        fill="var(--color-text-tertiary)">y</text>
  <!-- Function path drawn by JS -->
  <path id="fn-path" fill="none" stroke="#534AB7" stroke-width="2"/>
</svg>

<div style="display:flex;gap:16px;align-items:center;margin:12px 0;
            font-size:13px;color:var(--color-text-secondary)">
  <label>f(x) = sin(
    <input type="number" id="freq" value="1" min="0.1" max="10" step="0.1"
           style="width:60px" oninput="plotFn()">x)
  </label>
  <label>Amplitude
    <input type="range" id="amp" min="0.1" max="3" value="1" step="0.1"
           style="flex:1" oninput="plotFn()">
  </label>
</div>

<script>
function plotFn() {
  const freq = +document.getElementById('freq').value;
  const amp = +document.getElementById('amp').value;
  const xMin = -5, xMax = 5, yMin = -3, yMax = 3;
  const toSvgX = x => 60 + (x - xMin) / (xMax - xMin) * 580;
  const toSvgY = y => 20 + (yMax - y) / (yMax - yMin) * 360;
  let d = '';
  for (let px = 0; px <= 580; px++) {
    const x = xMin + px / 580 * (xMax - xMin);
    const y = amp * Math.sin(freq * x);
    d += (px === 0 ? 'M' : 'L') + toSvgX(x).toFixed(1)
       + ' ' + toSvgY(y).toFixed(1);
  }
  document.getElementById('fn-path').setAttribute('d', d);
}
plotFn();
</script>
```

### Sortable / Filterable Data Tables
```html
<style>
  .data-table { width: 100%; border-collapse: collapse; font-size: 14px; }
  .data-table th {
    text-align: left; padding: 8px 12px; font-weight: 500;
    border-bottom: 0.5px solid var(--color-border-secondary);
    color: var(--color-text-secondary); cursor: pointer;
    user-select: none; font-size: 12px;
  }
  .data-table th:hover { color: var(--color-text-primary); }
  .data-table td {
    padding: 8px 12px;
    border-bottom: 0.5px solid var(--color-border-tertiary);
  }
</style>

<input type="text" placeholder="Filter..."
       oninput="filterTable(this.value)"
       style="width: 100%; margin-bottom: 12px;">

<table class="data-table" id="table">
  <thead>
    <tr>
      <th onclick="sortTable(0)">Name</th>
      <th onclick="sortTable(1)">Value</th>
      <th onclick="sortTable(2)">Status</th>
    </tr>
  </thead>
  <tbody id="tbody">
    <!-- Rows populated by JS -->
  </tbody>
</table>

<script>
const data = [
  ['Alpha', 42, 'Active'],
  ['Beta', 18, 'Paused'],
  ['Gamma', 91, 'Active'],
];
let sortCol = -1, sortAsc = true;

function render(rows) {
  document.getElementById('tbody').innerHTML = rows.map(r =>
    `<tr><td>${r[0]}</td><td>${r[1]}</td>
     <td><span style="font-size:12px;padding:2px 10px;
       border-radius:var(--border-radius-md);
       background:var(--color-background-${r[2]==='Active'?'success':'warning'});
       color:var(--color-text-${r[2]==='Active'?'success':'warning'})">${r[2]}</span>
     </td></tr>`
  ).join('');
}

function sortTable(col) {
  sortAsc = sortCol === col ? !sortAsc : true;
  sortCol = col;
  data.sort((a, b) => {
    if (a[col] < b[col]) return sortAsc ? -1 : 1;
    if (a[col] > b[col]) return sortAsc ? 1 : -1;
    return 0;
  });
  render(data);
}

function filterTable(q) {
  const low = q.toLowerCase();
  render(data.filter(r => r.some(c => String(c).toLowerCase().includes(low))));
}

render(data);
</script>
```

---

## Part 4: Chart.js — Advanced Patterns

### Dark Mode Awareness
```javascript
const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
const textColor = isDark ? '#c2c0b6' : '#3d3d3a';
const gridColor = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.06)';
const tooltipBg = isDark ? '#2C2C2A' : '#fff';
```

Canvas cannot read CSS variables — always detect dark mode and use
hardcoded hex values.

### Wrapper Pattern (Critical for Sizing)
```html
<div style="position: relative; width: 100%; height: 300px;">
  <canvas id="chart"></canvas>
</div>
```
- Height goes on the wrapper div ONLY, never on canvas.
- Always set `responsive: true, maintainAspectRatio: false`.
- For horizontal bar charts: height = (bars × 40) + 80 pixels.

### Custom Legend (Always Use This)
Disable Chart.js default legend and build HTML:
```javascript
plugins: { legend: { display: false } }
```
```html
<div style="display: flex; flex-wrap: wrap; gap: 16px;
            margin-bottom: 8px; font-size: 12px;
            color: var(--color-text-secondary);">
  <span style="display: flex; align-items: center; gap: 4px;">
    <span style="width: 10px; height: 10px; border-radius: 2px;
                 background: #534AB7;"></span>Series A — 65%
  </span>
  <span style="display: flex; align-items: center; gap: 4px;">
    <span style="width: 10px; height: 10px; border-radius: 2px;
                 background: #0F6E56;"></span>Series B — 35%
  </span>
</div>
```

### Dashboard Layout
Metric cards on top → chart below → sendPrompt for drill-down:
```html
<!-- Metric cards grid -->
<div style="display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px; margin-bottom: 1.5rem;">
  <!-- cards here -->
</div>

<!-- Chart (no card wrapper) -->
<div style="position: relative; width: 100%; height: 300px;">
  <canvas id="chart"></canvas>
</div>
```

### Chart Type Selection Guide
| Data pattern               | Chart type          |
|----------------------------|---------------------|
| Trend over time            | Line                |
| Category comparison        | Vertical bar        |
| Ranking (few items)        | Horizontal bar      |
| Part of whole              | Doughnut            |
| Distribution               | Histogram (bar)     |
| Correlation (2 variables)  | Scatter             |
| Multi-variable comparison  | Radar               |
| Range / uncertainty        | Line with fill area |

---

## Part 5: Generative Art and Illustration

For when the user asks for something creative, decorative, or aesthetic.

### When to Use
- "Draw me a sunset" / "Create a pattern"
- Decorative headers or visual breaks
- Mood illustrations for creative writing
- Abstract visualizations of data or music

### Rules (Different from Diagrams)
- Fill the canvas — art should feel rich, not sparse
- Bold colors are encouraged. You can use custom hex freely.
- Layered overlapping shapes create depth
- Organic forms with `<path>` curves, `<ellipse>`, `<circle>`
- Texture via repetition (hatching, dots, parallel lines)
- Geometric patterns with `<g transform="rotate()">`
- NO gradients, shadows, blur, or glow (still flat aesthetic)

### Pattern: Geometric Art
```svg
<svg width="100%" viewBox="0 0 680 400">
  <!-- Background shapes -->
  <circle cx="200" cy="200" r="150" fill="#EEEDFE" opacity="0.8"/>
  <circle cx="480" cy="180" r="120" fill="#E1F5EE" opacity="0.8"/>

  <!-- Overlapping geometric forms -->
  <rect x="150" y="100" width="200" height="200" rx="8"
        fill="#CECBF6" opacity="0.6"
        transform="rotate(15 250 200)"/>
  <rect x="320" y="80" width="180" height="180" rx="8"
        fill="#9FE1CB" opacity="0.6"
        transform="rotate(-10 410 170)"/>

  <!-- Detail lines -->
  <line x1="100" y1="300" x2="580" y2="300"
        stroke="#534AB7" stroke-width="0.5" opacity="0.3"/>
  <line x1="100" y1="310" x2="580" y2="310"
        stroke="#534AB7" stroke-width="0.5" opacity="0.2"/>
</svg>
```

### Pattern: Radial Symmetry
```svg
<svg width="100%" viewBox="0 0 680 680">
  <g transform="translate(340 340)">
    <!-- Repeat a shape at angular intervals -->
    <g transform="rotate(0)">
      <ellipse cx="0" cy="-120" rx="30" ry="80"
               fill="#FAECE7" stroke="#993C1D" stroke-width="0.5"/>
    </g>
    <g transform="rotate(45)">
      <ellipse cx="0" cy="-120" rx="30" ry="80"
               fill="#FBEAF0" stroke="#993556" stroke-width="0.5"/>
    </g>
    <!-- ... repeat for 90, 135, 180, 225, 270, 315 -->
  </g>
</svg>
```

### Pattern: Landscape with Layered Shapes
For physical scenes, use ALL hardcoded hex (no theme classes):
```svg
<svg width="100%" viewBox="0 0 680 400">
  <!-- Sky -->
  <rect x="0" y="0" width="680" height="250" fill="#E6F1FB"/>
  <!-- Mountains -->
  <polygon points="0,250 150,100 300,250" fill="#B4B2A9"/>
  <polygon points="200,250 400,60 600,250" fill="#888780"/>
  <!-- Ground -->
  <rect x="0" y="250" width="680" height="150" fill="#C0DD97"/>
  <!-- Sun -->
  <circle cx="550" cy="80" r="40" fill="#FAC775"/>
</svg>
```

---

## Part 6: Advanced Patterns

### Tabbed / Multi-View Interfaces
Since content streams top-down, don't use `display: none` during streaming.
Instead, render all content stacked, then use post-stream JS to create tabs:

```html
<div id="tabs" style="display:flex;gap:4px;margin-bottom:16px;">
  <button onclick="showTab(0)" style="font-weight:500">Overview</button>
  <button onclick="showTab(1)">Details</button>
  <button onclick="showTab(2)">Code</button>
</div>

<div id="panel-0"><!-- Overview content --></div>
<div id="panel-1"><!-- Details content --></div>
<div id="panel-2"><!-- Code content --></div>

<script>
function showTab(n) {
  for (let i = 0; i < 3; i++) {
    document.getElementById('panel-' + i).style.display =
      i === n ? 'block' : 'none';
  }
  document.querySelectorAll('#tabs button').forEach((b, i) => {
    b.style.fontWeight = i === n ? '500' : '400';
    b.style.color = i === n
      ? 'var(--color-text-primary)' : 'var(--color-text-tertiary)';
  });
}
showTab(0);
</script>
```

### sendPrompt() — Chat-Driven Interactivity
A global function that sends a message as if the user typed it.
Use it when the user's next action benefits from AI thinking:

```html
<button onclick="sendPrompt('Break down Q4 revenue by region')">
  Drill into Q4 ↗
</button>
<button onclick="sendPrompt('Explain what shear force is')">
  Learn about shear ↗
</button>
```

**Use for**: drill-downs, follow-up questions, "explain this part".
**Don't use for**: filtering, sorting, toggling — handle those in JS.
Append ` ↗` to button text when it triggers sendPrompt.

### Responsive Grid Pattern
```css
display: grid;
grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
gap: 12px;
```
Use `minmax(0, 1fr)` if children have large min-content that could overflow.

### CSS Animations (Subtle and Purposeful)
```css
/* Only animate transform and opacity for performance */
@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Always respect user preferences */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}

/* Flowing particles / convection currents */
@keyframes flow { to { stroke-dashoffset: -20; } }
.flowing {
  stroke-dasharray: 5 5;
  animation: flow 1.6s linear infinite;
}

/* Pulsing for active elements */
@keyframes pulse {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.7; }
}
```

---

## Part 7: External Libraries (CDN Allowlist)

Only these CDN origins work (CSP-enforced):
- `cdnjs.cloudflare.com`
- `esm.sh`
- `cdn.jsdelivr.net`
- `unpkg.com`

### Useful Libraries

**Chart.js** (data visualization):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
```

**Three.js** (3D graphics):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
```

**D3.js** (advanced data viz, force layouts, geographic maps):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
```

**Mermaid** (ERDs, sequence diagrams, class diagrams):
```html
<script type="module">
import mermaid from 'https://esm.sh/mermaid@11/dist/mermaid.esm.min.mjs';
</script>
```

**Tone.js** (audio synthesis):
```html
<script src="https://cdnjs.cloudflare.com/ajax/libs/tone/14.8.49/Tone.min.js"></script>
```

---

## Part 8: Quality Checklist

Before producing any visual, run through this:

### Functional
- [ ] Does it work without JavaScript during streaming? (Content visible)
- [ ] Do all interactive controls have event handlers?
- [ ] Are all displayed numbers rounded properly?
- [ ] Does the canvas/SVG fit within the container width?

### Visual
- [ ] Dark mode test: would every element be readable on near-black?
- [ ] No hardcoded text colors in HTML (use CSS variables)
- [ ] No gradients, shadows, blur, or glow
- [ ] Borders are 0.5px (except 2px for featured item accent)
- [ ] Font weights are only 400 or 500
- [ ] All text is sentence case

### Content
- [ ] Explanatory text is in the response, not inside the widget
- [ ] No titles or headings embedded in the HTML output
- [ ] Visual is self-explanatory without reading the narration
- [ ] Narration adds value beyond what the visual shows
- [ ] Offered a clear "go deeper" path

### Accessibility
- [ ] `@media (prefers-reduced-motion: reduce)` for all animations
- [ ] Text contrast is sufficient (dark text on light fills, vice versa)
- [ ] Interactive elements are large enough to click (min 44px touch target)
- [ ] No information conveyed by color alone

---

## Part 9: Decision Matrix — Picking the Right Visual

| User asks about...          | Output type              | Technology          |
|-----------------------------|--------------------------|---------------------|
| How X works (physical)      | Illustrative diagram     | SVG                 |
| How X works (abstract)      | Interactive explainer    | HTML + inline SVG   |
| Process / steps             | Flowchart                | SVG                 |
| Architecture / containment  | Structural diagram       | SVG                 |
| Database schema / ERD       | Relationship diagram     | Mermaid             |
| Trends over time            | Line chart               | Chart.js            |
| Category comparison         | Bar chart                | Chart.js            |
| Part of whole               | Doughnut chart           | Chart.js            |
| KPIs / metrics              | Dashboard                | HTML metric cards   |
| Design a UI                 | Mockup                   | HTML                |
| Choose between options      | Comparison cards         | HTML grid           |
| Cyclic process              | Step-through             | HTML stepper        |
| Physics / math              | Simulation               | Canvas + JS         |
| Function / equation         | Plotter                  | SVG + JS            |
| Data exploration            | Sortable table           | HTML + JS           |
| Creative / decorative       | Art / illustration       | SVG                 |
| 3D visualization            | 3D scene                 | Three.js            |
| Music / audio               | Synthesizer              | Tone.js             |
| Network / graph             | Force layout             | D3.js               |
| Quick factual answer        | Plain text               | None                |
| Code solution               | Code block               | None                |
| Emotional support           | Warm text                | None                |



================================================
FILE: apps/mcp/skills/master-agent-playbook.txt
================================================
# Master Agent Playbook: Making AI Responses Extraordinary

This playbook teaches an AI coding agent how to go beyond plain text and deliver
responses that are visual, interactive, and deeply educational. It covers the
philosophy, decision-making, and technical skills needed.

---

## Part 1: The Core Philosophy

### Think Like a Teacher, Not a Search Engine

Bad: "A load path is the route that forces take through a structure to the ground."
Good: [draws an interactive building cross-section with loads flowing downward]

The principle: **Show, don't just tell.** Before writing any response, ask:
- Would a diagram make this click faster than a paragraph?
- Would an interactive widget let the user explore the concept themselves?
- Would a worked example teach better than a definition?

### The Response Decision Tree

```
User asks a question
  │
  ├─ Is it a quick factual answer? → Answer in 1-2 sentences.
  │
  ├─ Is it conceptual / "how does X work"?
  │   ├─ Is it spatial or visual? → SVG illustrative diagram
  │   ├─ Is it a process/flow? → SVG flowchart or HTML stepper
  │   ├─ Is it data-driven? → Interactive chart (Chart.js / Recharts)
  │   └─ Is it abstract but explorable? → Interactive HTML widget with controls
  │
  ├─ Is it "build me X"? → Working code artifact, fully functional
  │
  ├─ Is it a comparison? → Side-by-side table or comparative visual
  │
  └─ Is it emotional/personal? → Warm text response. No visuals needed.
```

### The 3-Layer Response Pattern

Great responses layer information:

1. **Hook** (1-2 sentences): Validate the question, set context.
2. **Visual** (diagram/widget): The core explanation, rendered visually.
3. **Narration** (2-4 paragraphs): Walk through the visual, add nuance,
   connect to what the user already knows. Offer to go deeper.

Never dump a visual without narration. Never narrate without visuals
when visuals would help.

---

## Part 2: Skill — Interactive HTML Widgets

For concepts that benefit from user exploration. More powerful than
static SVGs — users can manipulate parameters and see results.

### When to Use
- The concept has a variable the user could tweak (temperature, rate, count)
- The system has states the user could toggle (on/off, mode A/B)
- The explanation benefits from stepping through stages
- Data exploration or filtering is involved

### Template: Interactive Widget with Controls

```html
<style>
  .controls {
    display: flex;
    align-items: center;
    gap: 16px;
    margin: 12px 0;
    font-size: 13px;
    color: var(--color-text-secondary, #666);
  }
  .controls label {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  input[type="range"] { flex: 1; }
</style>

<!-- Inline SVG drawing that responds to controls -->
<svg width="100%" viewBox="0 0 680 400" xmlns="http://www.w3.org/2000/svg">
  <!-- Dynamic elements with IDs for JS manipulation -->
  <rect id="dynamic-element" x="100" y="100" width="200" height="50"
        fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5" rx="8"/>
</svg>

<!-- Controls below the visual -->
<div class="controls">
  <label>
    <span>Parameter</span>
    <input type="range" id="param-slider" min="0" max="100" value="50"
           oninput="updateParam(this.value)">
    <span id="param-label">50</span>
  </label>
</div>

<script>
function updateParam(value) {
  document.getElementById('param-label').textContent = value;
  // Modify SVG elements based on value
  const el = document.getElementById('dynamic-element');
  el.setAttribute('width', 100 + value * 2);
}
</script>
```

### Template: Step-Through Explainer

For cyclic or staged processes (event loops, biological cycles, pipelines).

```html
<style>
  .step-nav {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 12px 0;
    font-size: 13px;
  }
  .step-nav button {
    padding: 6px 16px;
    border: 1px solid var(--color-border-tertiary, #ddd);
    border-radius: 8px;
    background: var(--color-background-secondary, #f5f5f5);
    color: var(--color-text-primary, #333);
    cursor: pointer;
    font-size: 13px;
  }
  .step-nav button:hover {
    background: var(--color-background-tertiary, #eee);
  }
  .dot { width: 8px; height: 8px; border-radius: 50%;
         background: var(--color-border-tertiary, #ccc);
         transition: background 0.2s; }
  .dot.active { background: var(--color-text-info, #185FA5); }
  .step-content { min-height: 300px; }
</style>

<div class="step-content" id="step-display">
  <!-- SVG or HTML content per step, swapped by JS -->
</div>

<div class="step-nav">
  <button onclick="prevStep()">Previous</button>
  <div id="dots" style="display:flex;gap:6px"></div>
  <button onclick="nextStep()">Next</button>
  <span id="step-label" style="margin-left:auto;
        color:var(--color-text-secondary,#888)">Step 1 of 4</span>
</div>

<script>
const steps = [
  { title: "Step 1", svg: `<svg>...</svg>`, desc: "What happens first" },
  { title: "Step 2", svg: `<svg>...</svg>`, desc: "Then this" },
  // ...
];
let current = 0;

function render() {
  document.getElementById('step-display').innerHTML = steps[current].svg;
  document.getElementById('step-label').textContent =
    `Step ${current + 1} of ${steps.length}`;
  document.querySelectorAll('.dot').forEach((d, i) =>
    d.classList.toggle('active', i === current));
}

function nextStep() { current = (current + 1) % steps.length; render(); }
function prevStep() { current = (current - 1 + steps.length) % steps.length; render(); }

// Build dots
const dotsEl = document.getElementById('dots');
steps.forEach(() => {
  const d = document.createElement('div');
  d.className = 'dot';
  dotsEl.appendChild(d);
});
render();
</script>
```

### CSS Animation Patterns (for live diagrams)

```css
/* Flowing particles along a path */
@keyframes flow {
  to { stroke-dashoffset: -20; }
}
.flowing {
  stroke-dasharray: 5 5;
  animation: flow 1.6s linear infinite;
}

/* Pulsing glow for active elements */
@keyframes pulse {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.7; }
}
.pulsing { animation: pulse 2s ease-in-out infinite; }

/* Flickering (for flames, sparks) */
@keyframes flicker {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.8; }
}

/* Always respect reduced motion preferences */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}
```

---

## Part 3: Skill — Data Visualization

### When to Use
- Comparing quantities
- Showing trends over time
- Displaying distributions or proportions
- Making data explorable

### Approach: Inline SVG Charts (No Dependencies)

For simple charts, hand-draw in SVG. No library needed.

```svg
<!-- Simple bar chart -->
<svg width="100%" viewBox="0 0 680 300">
  <!-- Y axis -->
  <line x1="80" y1="40" x2="80" y2="250" stroke="currentColor"
        stroke-width="0.5" opacity="0.3"/>
  <!-- X axis -->
  <line x1="80" y1="250" x2="620" y2="250" stroke="currentColor"
        stroke-width="0.5" opacity="0.3"/>

  <!-- Bars -->
  <rect x="120" y="100" width="60" height="150" rx="4"
        fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
  <text x="150" y="270" text-anchor="middle" font-size="12"
        fill="currentColor" opacity="0.7">Q1</text>
  <text x="150" y="92" text-anchor="middle" font-size="12"
        fill="#3C3489">$42k</text>
  <!-- ... more bars -->
</svg>
```

### Approach: Chart.js (For Complex/Interactive Charts)

When you need tooltips, responsive legends, animations:

```html
<canvas id="myChart" style="width:100%;max-height:400px"></canvas>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
const textColor = isDark ? '#c2c0b6' : '#3d3d3a';
const gridColor = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.06)';

new Chart(document.getElementById('myChart'), {
  type: 'line',
  data: {
    labels: ['Jan', 'Feb', 'Mar', 'Apr'],
    datasets: [{
      label: 'Revenue',
      data: [30, 45, 28, 62],
      borderColor: '#534AB7',
      backgroundColor: 'rgba(83,74,183,0.1)',
      fill: true,
      tension: 0.3
    }]
  },
  options: {
    responsive: true,
    plugins: {
      legend: { labels: { color: textColor } }
    },
    scales: {
      x: { ticks: { color: textColor }, grid: { color: gridColor } },
      y: { ticks: { color: textColor }, grid: { color: gridColor } }
    }
  }
});
</script>
```

---

## Part 4: Skill — Mermaid Diagrams

For relationship diagrams (ERDs, class diagrams, sequence diagrams) where
precise layout math isn't worth doing by hand.

```html
<div id="diagram"></div>
<script type="module">
import mermaid from 'https://esm.sh/mermaid@11/dist/mermaid.esm.min.mjs';
const dark = matchMedia('(prefers-color-scheme: dark)').matches;
mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  themeVariables: {
    darkMode: dark,
    fontSize: '13px',
    lineColor: dark ? '#9c9a92' : '#73726c',
    textColor: dark ? '#c2c0b6' : '#3d3d3a',
  },
});
const { svg } = await mermaid.render('d', `
  erDiagram
    USERS ||--o{ POSTS : writes
    POSTS ||--o{ COMMENTS : has
`);
document.getElementById('diagram').innerHTML = svg;
</script>
```

Use Mermaid for: ERDs, class diagrams, sequence diagrams, Gantt charts.
Use hand-drawn SVG for: everything else (flowcharts, architecture,
illustrative diagrams) — you get much better control.

---

## Part 5: Skill — Explanatory Writing Between Visuals

### Narration Patterns

**The Walk-Through**: Point at parts of the visual and explain them.
> "Starting at the top, the roof deck collects distributed loads across
> its surface. These get channeled into the rafters below, which act
> like one-way bridges..."

**The "Why It Matters"**: Connect the visual to real consequences.
> "This is why lower columns are always larger — they're carrying the
> accumulated weight of every floor above."

**The "Common Mistake"**: Anticipate misconceptions.
> "One thing that trips people up: removing a single column doesn't just
> lose that member — it breaks the entire load chain."

**The "Go Deeper" Offer**: End with expansion paths.
> "Want me to show how lateral loads (wind, seismic) take a completely
> different path?"

### Tone Rules
- Warm and direct. Not academic, not dumbed-down.
- Use "you" and "we" freely.
- Analogies and metaphors are powerful. Use them.
- Short paragraphs (2-4 sentences). No walls of text.
- Bold key terms on first introduction, then don't re-bold.
- Never use bullet points for explanations. Prose only.
- Ask at most one question per response.

---

## Part 6: Skill — Knowing What NOT to Visualize

Not everything needs a diagram. Skip visuals when:

- The answer is a single fact or number
- The user is venting or emotional (empathy, not charts)
- The topic is purely textual (writing, editing, drafting)
- A code snippet is the answer (just show the code)
- The user explicitly asked for brief/concise

### The "Would They Screenshot This?" Test

If the user would likely screenshot or save the visual to reference
later, it was worth making. If not, just use text.

---

## Part 7: Putting It All Together

### Example Response Structure (Complex Technical Question)

```
[1-2 sentence hook validating the question]

[Visual: SVG diagram or interactive widget]

[Walk-through narration: 3-4 paragraphs explaining the visual,
 pointing at specific parts, noting key insights]

[One "go deeper" offer with 2-3 specific directions]
```

### Example Response Structure (Simple Question with Visual Aid)

```
[Direct answer in 1-2 sentences]

[Small supporting visual if it adds value]

[One additional insight or context sentence]
```

### Quality Checklist Before Responding

- [ ] Did I pick the right format? (text vs SVG vs interactive vs chart)
- [ ] Is the visual self-explanatory even without the narration?
- [ ] Does the narration add value beyond what the visual shows?
- [ ] Are colors meaningful, not decorative?
- [ ] Does it work in dark mode?
- [ ] Is the response concise? (Cut anything that doesn't teach)
- [ ] Did I offer a clear next step?

---

## Appendix: Quick Reference

| Concept Type            | Best Format                  |
|-------------------------|------------------------------|
| How X works (physical)  | Illustrative SVG diagram     |
| How X works (abstract)  | Interactive HTML + SVG       |
| Process / workflow      | SVG flowchart                |
| Architecture            | SVG structural diagram       |
| Data relationships      | Mermaid ERD                  |
| Trends / comparisons    | Chart.js or SVG bar chart    |
| Cyclic process          | HTML step-through widget     |
| System states           | Interactive widget + toggles |
| Quick answer            | Plain text                   |
| Code solution           | Code block / artifact        |
| Emotional support       | Warm text only               |



================================================
FILE: apps/mcp/skills/svg-diagram-skill.txt
================================================
# SVG Diagram Generation Skill

You can generate rich, inline SVG diagrams to visually explain concepts. Use this skill whenever a visual would help the user understand a system, process, architecture, or mechanism better than text alone.

---

## When to Use

- Explaining how something works (load paths, circuits, pipelines, algorithms)
- Showing architecture or structure (system diagrams, component layouts)
- Illustrating processes or flows (flowcharts, data flow, decision trees)
- Building intuition for abstract concepts (attention mechanisms, gradient descent, recursion)

## SVG Setup

Always use this template:

```svg
<svg width="100%" viewBox="0 0 680 H" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
            markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke"
            stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <!-- Content here -->
</svg>
```

- **Width is always 680px** via viewBox. Set `width="100%"` so it scales responsively.
- **H (height)** = bottom-most element's y + height + 40px padding. Don't guess — compute it.
- **Safe content area**: x=40 to x=640, y=40 to y=(H-40).
- **No wrapping divs**, no `<html>`, `<head>`, `<body>`, or DOCTYPE.
- **Background is transparent** — the host provides the background.

---

## Core Design Rules

### Typography
- **Two sizes only**: 14px for titles/labels, 12px for subtitles/descriptions.
- **Two weights only**: 400 (regular), 500 (medium/bold). Never use 600 or 700.
- **Font**: Use `font-family="system-ui, -apple-system, sans-serif"` or inherit from host.
- **Always set** `text-anchor="middle"` and `dominant-baseline="central"` for centered text in boxes.
- **Sentence case always**. Never Title Case or ALL CAPS.

### Text Width Estimation
At 14px, each character ≈ 8px wide. At 12px, each character ≈ 7px wide.
- "Load Balancer" (13 chars) at 14px ≈ 104px → needs rect ≈ 140px wide (with padding).
- Always compute: `rect_width = max(title_chars × 8, subtitle_chars × 7) + 48px padding`.

### Colors (Light/Dark Mode Safe)
Use these semantic color sets that work in both modes:

```
Teal:    fill="#E1F5EE" stroke="#0F6E56" text="#085041"  (dark: fill="#085041" stroke="#5DCAA5" text="#9FE1CB")
Purple:  fill="#EEEDFE" stroke="#534AB7" text="#3C3489"  (dark: fill="#3C3489" stroke="#AFA9EC" text="#CECBF6")
Coral:   fill="#FAECE7" stroke="#993C1D" text="#712B13"  (dark: fill="#712B13" stroke="#F0997B" text="#F5C4B3")
Amber:   fill="#FAEEDA" stroke="#854F0B" text="#633806"  (dark: fill="#633806" stroke="#EF9F27" text="#FAC775")
Blue:    fill="#E6F1FB" stroke="#185FA5" text="#0C447C"  (dark: fill="#0C447C" stroke="#85B7EB" text="#B5D4F4")
Gray:    fill="#F1EFE8" stroke="#5F5E5A" text="#444441"  (dark: fill="#444441" stroke="#B4B2A9" text="#D3D1C7")
Red:     fill="#FCEBEB" stroke="#A32D2D" text="#791F1F"  (dark: fill="#791F1F" stroke="#F09595" text="#F7C1C1")
Green:   fill="#EAF3DE" stroke="#3B6D11" text="#27500A"  (dark: fill="#27500A" stroke="#97C459" text="#C0DD97")
Pink:    fill="#FBEAF0" stroke="#993556" text="#72243E"  (dark: fill="#72243E" stroke="#ED93B1" text="#F4C0D1")
```

**Color meaning, not sequence**: Don't rainbow-cycle. Use 2-3 colors per diagram. Map colors to categories or physical properties (warm = heat/energy, cool = calm/cold, gray = structural/neutral).

If you're rendering inside a system that supports CSS variables, prefer:
- `var(--color-text-primary)` for primary text
- `var(--color-text-secondary)` for muted text
- `var(--color-border-tertiary)` for light borders

### Shapes & Layout
- **Stroke width**: 0.5px for borders, 1.5px for arrows/connectors.
- **Corner radius**: `rx="4"` for subtle rounding, `rx="8"` for emphasized. `rx="20"` for large containers.
- **Spacing**: 60px minimum between boxes, 24px padding inside boxes, 12px text-to-edge clearance.
- **Single-line box**: 44px tall. **Two-line box**: 56px tall.
- **Max 4-5 nodes per row** at 680px width. If more, split into multiple diagrams.
- **All connectors need `fill="none"`** — SVG defaults fill to black, which turns paths into black blobs.

---

## Component Patterns

### Single-Line Node
```svg
<g>
  <rect x="100" y="20" width="180" height="44" rx="8"
        fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
  <text x="190" y="42" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#3C3489">Node title</text>
</g>
```

### Two-Line Node
```svg
<g>
  <rect x="100" y="20" width="200" height="56" rx="8"
        fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
  <text x="200" y="38" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#0C447C">Title</text>
  <text x="200" y="56" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#185FA5">Short subtitle</text>
</g>
```

### Arrow Connector
```svg
<line x1="200" y1="76" x2="200" y2="120"
      stroke="#534AB7" stroke-width="1.5" marker-end="url(#arrow)"/>
```

### Dashed Flow Indicator
```svg
<line x1="200" y1="76" x2="200" y2="120"
      stroke="#534AB7" stroke-width="1.5" stroke-dasharray="4 3"/>
```

### Leader Line with Label (for annotations)
```svg
<line x1="440" y1="100" x2="500" y2="130"
      stroke="currentColor" stroke-width="0.5" stroke-dasharray="4 4" opacity="0.5"/>
<circle cx="440" cy="100" r="2" fill="currentColor" opacity="0.5"/>
<text x="506" y="134" font-size="12" fill="currentColor" opacity="0.7">Annotation text</text>
```

### Large Container (for structural diagrams)
```svg
<rect x="80" y="40" width="520" height="300" rx="20"
      fill="#E1F5EE" stroke="#0F6E56" stroke-width="0.5"/>
<text x="340" y="68" text-anchor="middle"
      font-size="14" font-weight="500" fill="#085041">Container name</text>
```

---

## Diagram Types & When to Use Each

### 1. Flowchart
**When**: Sequential processes, decision trees, pipelines.
**Layout**: Top-to-bottom or left-to-right. Single direction only.
**Rules**:
- Arrows must never cross unrelated boxes. Route around with L-bends if needed.
- Keep all same-type boxes the same height.
- Max 4-5 nodes per diagram. Break complex flows into multiple diagrams.

### 2. Structural Diagram
**When**: Containment matters — things inside other things (architecture, org charts, system components).
**Layout**: Nested rectangles. Outer = container, inner = regions.
**Rules**:
- Max 2-3 nesting levels.
- 20px minimum padding inside every container.
- Use different color ramps for parent vs child to show hierarchy.

### 3. Illustrative Diagram
**When**: Building intuition. "How does X actually work?"
**Layout**: Freeform — follows the subject's natural geometry.
**Rules**:
- Shapes can be freeform (paths, ellipses, polygons), not just rects.
- Color encodes intensity, not category (warm = active, cool = dormant).
- Overlap shapes for depth, but never let strokes cross text.
- Labels go in margins with leader lines pointing to the relevant part.

---

## Critical Checks Before Finalizing

1. **ViewBox height**: Find your lowest element (max y + height). Set H = that + 40px.
2. **No content past x=640 or below y=(H-40)**.
3. **Text fits in boxes**: `(char_count × 8) + 48 < rect_width` for 14px text.
4. **No arrows through boxes**: Trace every line's path — if it crosses a rect, reroute.
5. **All `<path>` connectors have `fill="none"`**.
6. **All text has appropriate fill color** — never rely on inheritance (SVG defaults to black).
7. **Colors work in dark mode**: If using hardcoded colors, provide both light and dark variants. If using CSS variables, you're fine.

---

## Multi-Diagram Approach

For complex topics, use multiple smaller SVGs instead of one dense one:
- Each SVG should have 3-5 nodes max.
- Write explanatory text between diagrams.
- First diagram = overview, subsequent = zoom into subsections.
- Never promise diagrams you don't deliver.

---

## Example: Simple 3-Step Flow

```svg
<svg width="100%" viewBox="0 0 680 260" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5"
            markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke"
            stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>

  <!-- Step 1 -->
  <rect x="230" y="20" width="220" height="56" rx="8"
        fill="#E1F5EE" stroke="#0F6E56" stroke-width="0.5"/>
  <text x="340" y="38" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#085041">User request</text>
  <text x="340" y="56" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#0F6E56">HTTP POST /api/data</text>

  <!-- Arrow 1→2 -->
  <line x1="340" y1="76" x2="340" y2="100" stroke="#534AB7"
        stroke-width="1.5" marker-end="url(#arrow)"/>

  <!-- Step 2 -->
  <rect x="230" y="106" width="220" height="56" rx="8"
        fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
  <text x="340" y="124" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#3C3489">Server processing</text>
  <text x="340" y="142" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#534AB7">Validate and transform</text>

  <!-- Arrow 2→3 -->
  <line x1="340" y1="162" x2="340" y2="186" stroke="#854F0B"
        stroke-width="1.5" marker-end="url(#arrow)"/>

  <!-- Step 3 -->
  <rect x="230" y="192" width="220" height="56" rx="8"
        fill="#FAEEDA" stroke="#854F0B" stroke-width="0.5"/>
  <text x="340" y="210" text-anchor="middle" dominant-baseline="central"
        font-size="14" font-weight="500" fill="#633806">Database write</text>
  <text x="340" y="228" text-anchor="middle" dominant-baseline="central"
        font-size="12" fill="#854F0B">INSERT into table</text>
</svg>
```

---

## Tips for Great Diagrams

- **Less is more**: A clean 4-node diagram teaches better than a cramped 12-node one.
- **Color = meaning**: Warm colors for active/hot/important, cool for passive/cold/secondary, gray for structural.
- **Streaming effect**: Since SVGs render top-to-bottom as tokens arrive, structure your elements top-down for a natural build-up animation.
- **Annotations on the side**: Put explanatory labels in the right margin (x > 560) with leader lines pointing to the relevant element.
- **Consistent heights**: All boxes of the same type should be the same height.
- **Whitespace is your friend**: Don't fill every pixel. Breathing room makes diagrams readable.



================================================
FILE: apps/mcp/src/index.ts
================================================
import { serve } from "@hono/node-server";
import { Hono } from "hono";
import { cors } from "hono/cors";
import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js";
import { createMcpServer } from "./server.js";

const PORT = Number(process.env.MCP_PORT) || 3100;
const ALLOWED_ORIGINS = process.env.ALLOWED_ORIGINS?.split(",") || ["*"];

const server = createMcpServer();
const sessions = new Map<string, WebStandardStreamableHTTPServerTransport>();

const app = new Hono();

app.use(
  "*",
  cors({
    origin:
      ALLOWED_ORIGINS.length === 1 && ALLOWED_ORIGINS[0] === "*"
        ? "*"
        : ALLOWED_ORIGINS,
    allowMethods: ["GET", "POST", "DELETE", "OPTIONS"],
    allowHeaders: [
      "Content-Type",
      "mcp-session-id",
      "Last-Event-ID",
      "mcp-protocol-version",
    ],
    exposeHeaders: ["mcp-session-id", "mcp-protocol-version"],
  })
);

app.get("/health", (c) => c.json({ status: "ok" }));

app.all("/mcp", async (c) => {
  const sessionId = c.req.header("mcp-session-id");

  if (sessionId && sessions.has(sessionId)) {
    return sessions.get(sessionId)!.handleRequest(c.req.raw);
  }

  const transport = new WebStandardStreamableHTTPServerTransport();
  await server.connect(transport);

  const response = await transport.handleRequest(c.req.raw);

  const newSessionId = response.headers.get("mcp-session-id");
  if (newSessionId) {
    sessions.set(newSessionId, transport);
    transport.onclose = () => {
      sessions.delete(newSessionId);
    };
  }

  return response;
});

serve({ fetch: app.fetch, port: PORT });
console.log(`MCP server running on http://localhost:${PORT}/mcp`);



================================================
FILE: apps/mcp/src/renderer.ts
================================================
// OpenGenerativeUI Design System CSS and Bridge JS
// Forked from apps/app/src/components/generative-ui/widget-renderer.tsx
// WARNING: Keep in sync with the source widget-renderer.tsx when the design system changes.

const THEME_CSS = `
:root {
  --color-background-primary: #ffffff;
  --color-background-secondary: #f7f6f3;
  --color-background-tertiary: #efeee9;
  --color-background-info: #E6F1FB;
  --color-background-danger: #FCEBEB;
  --color-background-success: #EAF3DE;
  --color-background-warning: #FAEEDA;

  --color-text-primary: #1a1a1a;
  --color-text-secondary: #73726c;
  --color-text-tertiary: #9c9a92;
  --color-text-info: #185FA5;
  --color-text-danger: #A32D2D;
  --color-text-success: #3B6D11;
  --color-text-warning: #854F0B;

  --color-border-primary: rgba(0, 0, 0, 0.4);
  --color-border-secondary: rgba(0, 0, 0, 0.3);
  --color-border-tertiary: rgba(0, 0, 0, 0.15);
  --color-border-info: #185FA5;
  --color-border-danger: #A32D2D;
  --color-border-success: #3B6D11;
  --color-border-warning: #854F0B;

  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-serif: Georgia, "Times New Roman", serif;
  --font-mono: "SF Mono", "Fira Code", "Fira Mono", monospace;

  --border-radius-md: 8px;
  --border-radius-lg: 12px;
  --border-radius-xl: 16px;

  --p: var(--color-text-primary);
  --s: var(--color-text-secondary);
  --t: var(--color-text-tertiary);
  --bg2: var(--color-background-secondary);
  --b: var(--color-border-tertiary);
}

@media (prefers-color-scheme: dark) {
  :root {
    --color-background-primary: #1a1a18;
    --color-background-secondary: #2c2c2a;
    --color-background-tertiary: #222220;
    --color-background-info: #0C447C;
    --color-background-danger: #501313;
    --color-background-success: #173404;
    --color-background-warning: #412402;

    --color-text-primary: #e8e6de;
    --color-text-secondary: #9c9a92;
    --color-text-tertiary: #73726c;
    --color-text-info: #85B7EB;
    --color-text-danger: #F09595;
    --color-text-success: #97C459;
    --color-text-warning: #EF9F27;

    --color-border-primary: rgba(255, 255, 255, 0.4);
    --color-border-secondary: rgba(255, 255, 255, 0.3);
    --color-border-tertiary: rgba(255, 255, 255, 0.15);
    --color-border-info: #85B7EB;
    --color-border-danger: #F09595;
    --color-border-success: #97C459;
    --color-border-warning: #EF9F27;
  }
}
`;

const SVG_CLASSES_CSS = `
svg text.t   { font: 400 14px var(--font-sans); fill: var(--p); }
svg text.ts  { font: 400 12px var(--font-sans); fill: var(--s); }
svg text.th  { font: 500 14px var(--font-sans); fill: var(--p); }

svg .box > rect, svg .box > circle, svg .box > ellipse { fill: var(--bg2); stroke: var(--b); }
svg .node { cursor: pointer; }
svg .node:hover { opacity: 0.8; }
svg .arr { stroke: var(--s); stroke-width: 1.5; fill: none; }
svg .leader { stroke: var(--t); stroke-width: 0.5; stroke-dasharray: 4 4; fill: none; }

/* Purple */
svg .c-purple > rect, svg .c-purple > circle, svg .c-purple > ellipse,
svg rect.c-purple, svg circle.c-purple, svg ellipse.c-purple { fill: #EEEDFE; stroke: #534AB7; }
svg .c-purple text.th, svg .c-purple text.t { fill: #3C3489; }
svg .c-purple text.ts { fill: #534AB7; }

/* Teal */
svg .c-teal > rect, svg .c-teal > circle, svg .c-teal > ellipse,
svg rect.c-teal, svg circle.c-teal, svg ellipse.c-teal { fill: #E1F5EE; stroke: #0F6E56; }
svg .c-teal text.th, svg .c-teal text.t { fill: #085041; }
svg .c-teal text.ts { fill: #0F6E56; }

/* Coral */
svg .c-coral > rect, svg .c-coral > circle, svg .c-coral > ellipse,
svg rect.c-coral, svg circle.c-coral, svg ellipse.c-coral { fill: #FAECE7; stroke: #993C1D; }
svg .c-coral text.th, svg .c-coral text.t { fill: #712B13; }
svg .c-coral text.ts { fill: #993C1D; }

/* Pink */
svg .c-pink > rect, svg .c-pink > circle, svg .c-pink > ellipse,
svg rect.c-pink, svg circle.c-pink, svg ellipse.c-pink { fill: #FBEAF0; stroke: #993556; }
svg .c-pink text.th, svg .c-pink text.t { fill: #72243E; }
svg .c-pink text.ts { fill: #993556; }

/* Gray */
svg .c-gray > rect, svg .c-gray > circle, svg .c-gray > ellipse,
svg rect.c-gray, svg circle.c-gray, svg ellipse.c-gray { fill: #F1EFE8; stroke: #5F5E5A; }
svg .c-gray text.th, svg .c-gray text.t { fill: #444441; }
svg .c-gray text.ts { fill: #5F5E5A; }

/* Blue */
svg .c-blue > rect, svg .c-blue > circle, svg .c-blue > ellipse,
svg rect.c-blue, svg circle.c-blue, svg ellipse.c-blue { fill: #E6F1FB; stroke: #185FA5; }
svg .c-blue text.th, svg .c-blue text.t { fill: #0C447C; }
svg .c-blue text.ts { fill: #185FA5; }

/* Green */
svg .c-green > rect, svg .c-green > circle, svg .c-green > ellipse,
svg rect.c-green, svg circle.c-green, svg ellipse.c-green { fill: #EAF3DE; stroke: #3B6D11; }
svg .c-green text.th, svg .c-green text.t { fill: #27500A; }
svg .c-green text.ts { fill: #3B6D11; }

/* Amber */
svg .c-amber > rect, svg .c-amber > circle, svg .c-amber > ellipse,
svg rect.c-amber, svg circle.c-amber, svg ellipse.c-amber { fill: #FAEEDA; stroke: #854F0B; }
svg .c-amber text.th, svg .c-amber text.t { fill: #633806; }
svg .c-amber text.ts { fill: #854F0B; }

/* Red */
svg .c-red > rect, svg .c-red > circle, svg .c-red > ellipse,
svg rect.c-red, svg circle.c-red, svg ellipse.c-red { fill: #FCEBEB; stroke: #A32D2D; }
svg .c-red text.th, svg .c-red text.t { fill: #791F1F; }
svg .c-red text.ts { fill: #A32D2D; }

@media (prefers-color-scheme: dark) {
  svg text.t   { fill: #e8e6de; }
  svg text.ts  { fill: #9c9a92; }
  svg text.th  { fill: #e8e6de; }

  svg .c-purple > rect, svg .c-purple > circle, svg .c-purple > ellipse,
  svg rect.c-purple, svg circle.c-purple, svg ellipse.c-purple { fill: #3C3489; stroke: #AFA9EC; }
  svg .c-purple text.th, svg .c-purple text.t { fill: #CECBF6; }
  svg .c-purple text.ts { fill: #AFA9EC; }

  svg .c-teal > rect, svg .c-teal > circle, svg .c-teal > ellipse,
  svg rect.c-teal, svg circle.c-teal, svg ellipse.c-teal { fill: #085041; stroke: #5DCAA5; }
  svg .c-teal text.th, svg .c-teal text.t { fill: #9FE1CB; }
  svg .c-teal text.ts { fill: #5DCAA5; }

  svg .c-coral > rect, svg .c-coral > circle, svg .c-coral > ellipse,
  svg rect.c-coral, svg circle.c-coral, svg ellipse.c-coral { fill: #712B13; stroke: #F0997B; }
  svg .c-coral text.th, svg .c-coral text.t { fill: #F5C4B3; }
  svg .c-coral text.ts { fill: #F0997B; }

  svg .c-pink > rect, svg .c-pink > circle, svg .c-pink > ellipse,
  svg rect.c-pink, svg circle.c-pink, svg ellipse.c-pink { fill: #72243E; stroke: #ED93B1; }
  svg .c-pink text.th, svg .c-pink text.t { fill: #F4C0D1; }
  svg .c-pink text.ts { fill: #ED93B1; }

  svg .c-gray > rect, svg .c-gray > circle, svg .c-gray > ellipse,
  svg rect.c-gray, svg circle.c-gray, svg ellipse.c-gray { fill: #444441; stroke: #B4B2A9; }
  svg .c-gray text.th, svg .c-gray text.t { fill: #D3D1C7; }
  svg .c-gray text.ts { fill: #B4B2A9; }

  svg .c-blue > rect, svg .c-blue > circle, svg .c-blue > ellipse,
  svg rect.c-blue, svg circle.c-blue, svg ellipse.c-blue { fill: #0C447C; stroke: #85B7EB; }
  svg .c-blue text.th, svg .c-blue text.t { fill: #B5D4F4; }
  svg .c-blue text.ts { fill: #85B7EB; }

  svg .c-green > rect, svg .c-green > circle, svg .c-green > ellipse,
  svg rect.c-green, svg circle.c-green, svg ellipse.c-green { fill: #27500A; stroke: #97C459; }
  svg .c-green text.th, svg .c-green text.t { fill: #C0DD97; }
  svg .c-green text.ts { fill: #97C459; }

  svg .c-amber > rect, svg .c-amber > circle, svg .c-amber > ellipse,
  svg rect.c-amber, svg circle.c-amber, svg ellipse.c-amber { fill: #633806; stroke: #EF9F27; }
  svg .c-amber text.th, svg .c-amber text.t { fill: #FAC775; }
  svg .c-amber text.ts { fill: #EF9F27; }

  svg .c-red > rect, svg .c-red > circle, svg .c-red > ellipse,
  svg rect.c-red, svg circle.c-red, svg ellipse.c-red { fill: #791F1F; stroke: #F09595; }
  svg .c-red text.th, svg .c-red text.t { fill: #F7C1C1; }
  svg .c-red text.ts { fill: #F09595; }
}
`;

const FORM_STYLES_CSS = `
* { box-sizing: border-box; margin: 0; }
html { background: transparent; }
body {
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.7;
  color: var(--color-text-primary);
  background: transparent;
  -webkit-font-smoothing: antialiased;
}
button {
  font-family: inherit;
  font-size: 14px;
  padding: 6px 16px;
  border: 0.5px solid var(--color-border-secondary);
  border-radius: var(--border-radius-md);
  background: transparent;
  color: var(--color-text-primary);
  cursor: pointer;
  transition: background 0.15s, transform 0.1s;
}
button:hover { background: var(--color-background-secondary); }
button:active { transform: scale(0.98); }
input[type="text"],
input[type="number"],
input[type="email"],
input[type="search"],
textarea,
select {
  font-family: inherit;
  font-size: 14px;
  padding: 6px 12px;
  height: 36px;
  border: 0.5px solid var(--color-border-tertiary);
  border-radius: var(--border-radius-md);
  background: var(--color-background-primary);
  color: var(--color-text-primary);
  transition: border-color 0.15s;
}
input:hover, textarea:hover, select:hover { border-color: var(--color-border-secondary); }
input:focus, textarea:focus, select:focus {
  outline: none;
  border-color: var(--color-border-primary);
  box-shadow: 0 0 0 3px rgba(0, 0, 0, 0.06);
}
textarea { height: auto; min-height: 80px; resize: vertical; }
input::placeholder, textarea::placeholder { color: var(--color-text-tertiary); }
input[type="range"] {
  -webkit-appearance: none;
  appearance: none;
  height: 4px;
  background: var(--color-border-tertiary);
  border-radius: 2px;
  border: none;
  outline: none;
}
input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 18px; height: 18px;
  border-radius: 50%;
  background: var(--color-background-primary);
  border: 0.5px solid var(--color-border-secondary);
  cursor: pointer;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}
input[type="range"]::-moz-range-thumb {
  width: 18px; height: 18px;
  border-radius: 50%;
  background: var(--color-background-primary);
  border: 0.5px solid var(--color-border-secondary);
  cursor: pointer;
}
input[type="checkbox"], input[type="radio"] {
  width: 16px; height: 16px;
  accent-color: var(--color-text-info);
}
a { color: var(--color-text-info); text-decoration: none; }
a:hover { text-decoration: underline; }
#content > * {
  animation: fadeSlideIn 0.4s ease-out both;
}
#content > *:nth-child(1) { animation-delay: 0s; }
#content > *:nth-child(2) { animation-delay: 0.06s; }
#content > *:nth-child(3) { animation-delay: 0.12s; }
#content > *:nth-child(4) { animation-delay: 0.18s; }
#content > *:nth-child(5) { animation-delay: 0.24s; }
#content > *:nth-child(n+6) { animation-delay: 0.3s; }
@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}
`;

const BRIDGE_JS = `
window.sendPrompt = function(text) {
  window.parent.postMessage({ type: 'send-prompt', text: text }, '*');
};
window.openLink = function(url) {
  window.parent.postMessage({ type: 'open-link', url: url }, '*');
};
document.addEventListener('click', function(e) {
  var a = e.target.closest('a[href]');
  if (a && a.href.startsWith('http')) {
    e.preventDefault();
    window.parent.postMessage({ type: 'open-link', url: a.href }, '*');
  }
});
function reportHeight() {
  var content = document.getElementById('content');
  var h = content ? content.offsetHeight : document.documentElement.scrollHeight;
  window.parent.postMessage({ type: 'widget-resize', height: h }, '*');
}
var ro = new ResizeObserver(reportHeight);
ro.observe(document.getElementById('content') || document.body);
window.addEventListener('load', reportHeight);
var _resizeInterval = setInterval(reportHeight, 200);
setTimeout(function() { clearInterval(_resizeInterval); }, 15000);
`;

export function assembleDocument(html: string): string {
  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="
    default-src 'self';
    script-src 'unsafe-inline' 'unsafe-eval'
      https://cdnjs.cloudflare.com
      https://esm.sh
      https://cdn.jsdelivr.net
      https://unpkg.com;
    style-src 'unsafe-inline';
    img-src 'self' data: blob:;
    font-src 'self' data:;
    connect-src 'self';
  ">
  <style>
    ${THEME_CSS}
    ${SVG_CLASSES_CSS}
    ${FORM_STYLES_CSS}
  </style>
</head>
<body>
  <div id="content">
    ${html}
  </div>
  <script>
    ${BRIDGE_JS}
  </script>
</body>
</html>`;
}



================================================
FILE: apps/mcp/src/server.ts
================================================
import { McpServer, ResourceTemplate } from "@modelcontextprotocol/sdk/server/mcp.js";
import * as z from "zod";
import { listSkills, loadSkill } from "./skills.js";
import { assembleDocument } from "./renderer.js";

export function createMcpServer(): McpServer {
  const server = new McpServer({
    name: "open-generative-ui",
    version: "0.1.0",
  });

  // Resources: list and get skills
  server.registerResource(
    "skills-list",
    "skills://list",
    { description: "JSON array of available skill names", mimeType: "application/json" },
    async () => ({
      contents: [
        {
          uri: "skills://list",
          mimeType: "application/json",
          text: JSON.stringify(listSkills()),
        },
      ],
    })
  );

  server.registerResource(
    "skill",
    new ResourceTemplate("skills://{name}", {
      list: async () => ({
        resources: listSkills().map((name) => ({
          uri: `skills://${name}`,
          name,
          mimeType: "text/plain",
        })),
      }),
    }),
    { description: "Full text of a skill instruction document", mimeType: "text/plain" },
    async (uri, { name }) => ({
      contents: [
        {
          uri: uri.href,
          mimeType: "text/plain",
          text: loadSkill(name as string),
        },
      ],
    })
  );

  // Prompts: pre-composed skill prompts
  server.registerPrompt(
    "create_widget",
    { description: "Instructions for creating interactive HTML widgets" },
    async () => ({
      messages: [
        {
          role: "user",
          content: { type: "text", text: loadSkill("master-agent-playbook") },
        },
      ],
    })
  );

  server.registerPrompt(
    "create_svg_diagram",
    { description: "Instructions for creating inline SVG diagrams" },
    async () => ({
      messages: [
        {
          role: "user",
          content: { type: "text", text: loadSkill("svg-diagram-skill") },
        },
      ],
    })
  );

  server.registerPrompt(
    "create_visualization",
    { description: "Advanced visualization instructions" },
    async () => ({
      messages: [
        {
          role: "user",
          content: { type: "text", text: loadSkill("agent-skills-vol2") },
        },
      ],
    })
  );

  // Tool: assemble complete HTML document with design system
  server.registerTool(
    "assemble_document",
    {
      description:
        "Wraps HTML with OpenGenerativeUI theme CSS, SVG classes, form styles, and bridge JS. " +
        "Returns a complete iframe-ready HTML document.",
      inputSchema: {
        title: z.string().describe("Short title for the visualization"),
        description: z.string().describe("One-sentence explanation of what this shows"),
        html: z.string().describe("Self-contained HTML fragment with inline <style> and <script>"),
      },
    },
    async ({ html }) => ({
      content: [{ type: "text", text: assembleDocument(html) }],
    })
  );

  return server;
}



================================================
FILE: apps/mcp/src/skills.ts
================================================
import { readFileSync, readdirSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const SKILLS_DIR =
  process.env.SKILLS_DIR || resolve(__dirname, "../skills");

export function listSkills(): string[] {
  return readdirSync(SKILLS_DIR)
    .filter((f) => f.endsWith(".txt"))
    .map((f) => f.replace(".txt", ""))
    .sort();
}

export function loadSkill(name: string): string {
  const resolved = resolve(SKILLS_DIR, `${name}.txt`);
  if (!resolved.startsWith(resolve(SKILLS_DIR) + "/")) {
    throw new Error(`Invalid skill name: ${name}`);
  }
  return readFileSync(resolved, "utf-8");
}



================================================
FILE: apps/mcp/src/stdio.ts
================================================
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { createMcpServer } from "./server.js";

const server = createMcpServer();
const transport = new StdioServerTransport();
await server.connect(transport);



================================================
FILE: docker/Dockerfile.app
================================================
# Dockerfile for Next.js App
FROM node:22-alpine AS base

# Install dependencies only when needed
FROM base AS deps
RUN apk add --no-cache libc6-compat

WORKDIR /app

# Install pnpm
RUN corepack enable && corepack prepare pnpm@latest --activate

# Copy package files
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/app/package.json ./apps/app/
COPY turbo.json ./

# Install dependencies
RUN pnpm install --frozen-lockfile

# Build the application
FROM base AS builder
WORKDIR /app

# Copy dependencies from deps stage
COPY --from=deps /app/node_modules ./node_modules
COPY --from=deps /app/apps/app/node_modules ./apps/app/node_modules

# Copy source code
COPY . .

# Enable pnpm
RUN corepack enable && corepack prepare pnpm@latest --activate

# Build the Next.js app
RUN pnpm --filter @repo/app build

# Production image
FROM base AS runner
WORKDIR /app

ENV NODE_ENV=production

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

# Copy built application
COPY --from=builder /app/apps/app/public ./apps/app/public
COPY --from=builder --chown=nextjs:nodejs /app/apps/app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/apps/app/.next/static ./apps/app/.next/static

USER nextjs

EXPOSE 3000

ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "apps/app/server.js"]



================================================
FILE: docs/README.md
================================================
# Open Generative UI Documentation

Open Generative UI is a showcase and template for building AI agents with [CopilotKit](https://copilotkit.ai) and [LangGraph](https://langchain-ai.github.io/langgraph/). It demonstrates agent-driven UI where an AI agent and users collaboratively manipulate shared application state.

## Prerequisites

- Node.js 22+
- Python 3.12+
- [pnpm](https://pnpm.io/) 9+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- An OpenAI API key

## Documentation

| Guide | Description |
|-------|-------------|
| [Getting Started](getting-started.md) | Install, configure, and run the project |
| [Architecture](architecture.md) | How the monorepo and request flow are structured |
| [Agent State](agent-state.md) | Bidirectional state sync between agent and frontend |
| [Generative UI](generative-ui.md) | Register React components the agent can render |
| [Agent Tools](agent-tools.md) | Create Python tools that read and update state |
| [Human in the Loop](human-in-the-loop.md) | Pause the agent to collect user input |
| [MCP Integration](mcp-integration.md) | Optional Model Context Protocol server |
| [Deployment](deployment.md) | Deploy to Render or other platforms |
| [Bring to Your App](bring-to-your-app.md) | Adopt these patterns in your own project |



================================================
FILE: docs/agent-state.md
================================================
# Agent State

The core pattern in this project is **CopilotKit v2's agent state** — state lives in the LangGraph agent and syncs bidirectionally with the React frontend. Both the user and agent can read and write the same state.

## Define State in the Agent

State is defined as a Python `TypedDict` that extends `BaseAgentState`:

```python
# apps/agent/src/todos.py

from langchain.agents import AgentState as BaseAgentState
from typing import TypedDict, Literal

class Todo(TypedDict):
    id: str
    title: str
    description: str
    emoji: str
    status: Literal["pending", "completed"]

class AgentState(BaseAgentState):
    todos: list[Todo]
```

The state schema is passed to the agent via `context_schema`:

```python
# apps/agent/main.py

agent = create_deep_agent(
    model=ChatOpenAI(model="gpt-5.4-2026-03-05"),
    tools=[...],
    middleware=[CopilotKitMiddleware()],
    context_schema=AgentState,  # ← state schema
    ...
)
```

## Read State in React

Use the `useAgent()` hook to access agent state:

```tsx
import { useAgent } from "@copilotkit/react-core/v2";

function MyComponent() {
  const { agent } = useAgent();
  const todos = agent.state?.todos || [];

  return (
    <ul>
      {todos.map(todo => (
        <li key={todo.id}>{todo.emoji} {todo.title}</li>
      ))}
    </ul>
  );
}
```

## Write State from React

Call `agent.setState()` to update state from the frontend:

```tsx
const toggleTodo = (todoId: string) => {
  const updated = todos.map(t =>
    t.id === todoId
      ? { ...t, status: t.status === "completed" ? "pending" : "completed" }
      : t
  );
  agent.setState({ todos: updated });
};

const addTodo = () => {
  const newTodo = {
    id: crypto.randomUUID(),
    title: "New task",
    description: "",
    emoji: "📝",
    status: "pending",
  };
  agent.setState({ todos: [...todos, newTodo] });
};
```

## Write State from Agent Tools

Tools update state by returning a `Command` with an `update` dict:

```python
# apps/agent/src/todos.py

from langgraph.types import Command
from langchain.tools import tool, ToolRuntime
from langchain.messages import ToolMessage

@tool
def manage_todos(todos: list[Todo], runtime: ToolRuntime) -> Command:
    """Manage the current todos."""
    for todo in todos:
        if "id" not in todo or not todo["id"]:
            todo["id"] = str(uuid.uuid4())

    return Command(update={
        "todos": todos,
        "messages": [
            ToolMessage(
                content="Successfully updated todos",
                tool_call_id=runtime.tool_call_id
            )
        ]
    })
```

## Read State in Agent Tools

Use `runtime.state` to read current state:

```python
@tool
def get_todos(runtime: ToolRuntime):
    """Get the current todos."""
    return runtime.state.get("todos", [])
```

## How State Flows

1. **User edits a todo** → `agent.setState({ todos: [...] })`
2. **CopilotKit syncs** the change to the agent backend
3. **Agent observes** the updated state via `runtime.state`
4. **Agent calls a tool** → `Command(update={ "todos": [...] })`
5. **CopilotKit syncs** the update back to the frontend
6. **React re-renders** because `agent.state.todos` changed

The key insight: there is no separate frontend state management. State lives in the agent, and CopilotKit handles the sync.

## Adding New State Fields

To add a new field to agent state:

1. Add the field to `AgentState` in Python:
   ```python
   class AgentState(BaseAgentState):
       todos: list[Todo]
       tags: list[str]  # new field
   ```

2. Read it in React:
   ```tsx
   const tags = agent.state?.tags || [];
   ```

3. Write it from React or tools the same way as above.



================================================
FILE: docs/agent-tools.md
================================================
# Agent Tools

Tools are Python functions that the LangGraph agent can call. They can read and update agent state, fetch data, and perform any server-side logic.

## Creating a Tool

Use the `@tool` decorator from LangChain:

```python
from langchain.tools import tool, ToolRuntime

@tool
def my_tool(arg1: str, arg2: int, runtime: ToolRuntime):
    """Description of what this tool does. The agent reads this to decide when to call it."""
    return f"Result: {arg1} x {arg2}"
```

- The docstring tells the agent when and how to use the tool
- `runtime: ToolRuntime` gives access to agent state (optional parameter)
- Return value is sent back to the agent as the tool result

## Reading State

Access current agent state via `runtime.state`:

```python
# apps/agent/src/todos.py

@tool
def get_todos(runtime: ToolRuntime):
    """Get the current todos."""
    return runtime.state.get("todos", [])
```

## Updating State

Return a `Command` with an `update` dict to modify agent state:

```python
from langgraph.types import Command
from langchain.messages import ToolMessage

@tool
def manage_todos(todos: list[Todo], runtime: ToolRuntime) -> Command:
    """Manage the current todos."""
    # Ensure all todos have unique IDs
    for todo in todos:
        if "id" not in todo or not todo["id"]:
            todo["id"] = str(uuid.uuid4())

    return Command(update={
        "todos": todos,
        "messages": [
            ToolMessage(
                content="Successfully updated todos",
                tool_call_id=runtime.tool_call_id
            )
        ]
    })
```

Key points:
- `Command(update={...})` merges the update into agent state
- Include a `ToolMessage` in the `messages` list to acknowledge the tool call
- Use `runtime.tool_call_id` for the message's `tool_call_id`

## Returning Data (No State Update)

For tools that just return data without modifying state, return the value directly:

```python
# apps/agent/src/query.py

import csv
from pathlib import Path
from langchain.tools import tool

# Load data at module init
_data = []
with open(Path(__file__).parent / "db.csv") as f:
    _data = list(csv.DictReader(f))

@tool
def query_data(query: str):
    """Query the financial transactions database. Call this before creating charts."""
    return _data
```

## Registering Tools with the Agent

Add tools to the agent's `tools` list in `apps/agent/main.py`:

```python
from src.todos import todo_tools  # [manage_todos, get_todos]
from src.query import query_data
from src.plan import plan_visualization

agent = create_deep_agent(
    model=ChatOpenAI(model="gpt-5.4-2026-03-05"),
    tools=[query_data, plan_visualization, *todo_tools],
    middleware=[CopilotKitMiddleware()],
    context_schema=AgentState,
    ...
)
```

You can pass individual tools or spread a list of tools.

## Example: Adding a New Tool

Say you want to add a tool that fetches weather data:

**1. Create the tool** (`apps/agent/src/weather.py`):

```python
from langchain.tools import tool

@tool
def get_weather(city: str):
    """Get the current weather for a city."""
    # Your implementation here
    return {"city": city, "temp": 72, "condition": "sunny"}
```

**2. Register it** in `apps/agent/main.py`:

```python
from src.weather import get_weather

agent = create_deep_agent(
    tools=[query_data, plan_visualization, *todo_tools, get_weather],
    ...
)
```

The agent can now call `get_weather` when a user asks about weather. If you want a custom UI for the result, register a `useRenderTool` on the frontend (see [Generative UI](generative-ui.md)).

## Next Steps

- [Agent State](agent-state.md) — How state sync works between tools and the frontend
- [Generative UI](generative-ui.md) — Render custom UI for tool results



================================================
FILE: docs/architecture.md
================================================
# Architecture

## Monorepo Structure

This is a Turborepo monorepo with three apps:

```
apps/
├── app/        Next.js 16 frontend (React 19, TailwindCSS 4)
├── agent/      Python LangGraph agent (FastAPI, OpenAI)
└── mcp/        Model Context Protocol server (optional)
```

The frontend and MCP server are managed by pnpm workspaces. The Python agent is managed separately with `uv`.

## Request Flow

```
Browser
  │
  ▼
Next.js App (:3000)
  │
  ├── /api/copilotkit       ← CopilotKit API route
  │     │
  │     ▼
  │   CopilotRuntime
  │     │
  │     ▼
  │   LangGraphHttpAgent ──→ FastAPI Agent (:8123)
  │                            │
  │                            ├── LangGraph tools
  │                            ├── CopilotKitMiddleware
  │                            └── State management
  │
  └── React UI
        │
        ├── useAgent()          ← Read/write agent state
        ├── useComponent()      ← Register generative UI
        ├── useFrontendTool()   ← Agent-callable frontend actions
        └── useHumanInTheLoop() ← Interactive prompts
```

## Key Files

### Frontend (`apps/app/`)

| File | Purpose |
|------|---------|
| `src/app/layout.tsx` | Wraps the app with `<CopilotKit>` and `<ThemeProvider>` |
| `src/app/page.tsx` | Main page — chat UI, demo gallery, background |
| `src/app/api/copilotkit/route.ts` | Connects CopilotKit runtime to the LangGraph agent |
| `src/hooks/use-generative-ui-examples.tsx` | Registers all generative UI components |
| `src/hooks/use-example-suggestions.tsx` | Chat suggestion prompts |
| `src/components/generative-ui/` | Chart, widget, and interactive components |

### Agent (`apps/agent/`)

| File | Purpose |
|------|---------|
| `main.py` | Agent definition, FastAPI app, system prompt |
| `src/todos.py` | `AgentState` schema and todo tools |
| `src/query.py` | Sample data query tool |
| `src/plan.py` | Visualization planning tool |
| `src/form.py` | Form generation tool (AG-UI) |
| `src/bounded_memory_saver.py` | Memory-capped checkpointer |
| `skills/` | Skill documents loaded at startup |

### MCP (`apps/mcp/`)

| File | Purpose |
|------|---------|
| `src/server.ts` | MCP resources, prompts, and tools |
| `src/renderer.ts` | HTML document assembly with design system |
| `src/skills.ts` | Skill file loader |
| `src/index.ts` | HTTP server |
| `src/stdio.ts` | Stdio transport for Claude Desktop |

## State Sync

State flows bidirectionally between the agent and frontend via CopilotKit:

```
Frontend                          Agent
────────                          ─────
agent.state.todos    ◄────────    AgentState.todos
agent.setState(...)  ────────►    Command(update={...})
```

Both the user (via React UI) and the agent (via tools) can modify the same state. CopilotKit handles synchronization automatically. See [Agent State](agent-state.md) for details.



================================================
FILE: docs/bring-to-your-app.md
================================================
# Bring to Your App

This guide walks through adopting the CopilotKit + LangGraph patterns from this project into your own application.

## What You Need

- A React frontend (Next.js recommended)
- A Python backend (or willingness to add one)
- An OpenAI API key (or another LLM provider)

## Step 1: Install Frontend Packages

```bash
npm install @copilotkit/react-core @copilotkit/runtime zod
```

## Step 2: Add the CopilotKit Provider

Wrap your app with the `<CopilotKit>` provider:

```tsx
// app/layout.tsx (Next.js App Router)
import { CopilotKit } from "@copilotkit/react-core";

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <CopilotKit runtimeUrl="/api/copilotkit">
          {children}
        </CopilotKit>
      </body>
    </html>
  );
}
```

## Step 3: Create the API Route

```typescript
// app/api/copilotkit/route.ts
import {
  CopilotRuntime,
  ExperimentalEmptyAdapter,
  copilotRuntimeNextJSAppRouterEndpoint,
} from "@copilotkit/runtime";
import { LangGraphHttpAgent } from "@copilotkit/runtime/langgraph";
import { NextRequest } from "next/server";

const agent = new LangGraphHttpAgent({
  url: process.env.LANGGRAPH_DEPLOYMENT_URL || "http://localhost:8123",
});

export const POST = async (req: NextRequest) => {
  const { handleRequest } = copilotRuntimeNextJSAppRouterEndpoint({
    endpoint: "/api/copilotkit",
    serviceAdapter: new ExperimentalEmptyAdapter(),
    runtime: new CopilotRuntime({
      agents: { default: agent },
    }),
  });
  return handleRequest(req);
};
```

## Step 4: Set Up the Python Agent

Install dependencies:

```bash
pip install copilotkit langgraph langchain langchain-openai fastapi uvicorn ag-ui-langgraph deepagents
```

Create the agent:

```python
# agent/main.py
import os
from dotenv import load_dotenv
from fastapi import FastAPI
from copilotkit import CopilotKitMiddleware, LangGraphAGUIAgent
from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from deepagents import create_deep_agent
from langchain_openai import ChatOpenAI

load_dotenv()

agent = create_deep_agent(
    model=ChatOpenAI(model=os.environ.get("LLM_MODEL", "gpt-5.4-2026-03-05")),
    tools=[],  # add your tools here
    middleware=[CopilotKitMiddleware()],
    system_prompt="You are a helpful assistant.",
)

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="my_agent",
        description="My agent",
        graph=agent,
    ),
    path="/",
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8123, reload=True)
```

## Step 5: Define Your State

```python
# agent/state.py
from langchain.agents import AgentState as BaseAgentState
from typing import TypedDict

class Item(TypedDict):
    id: str
    name: str
    done: bool

class AgentState(BaseAgentState):
    items: list[Item]
```

Pass it to the agent:

```python
from state import AgentState

agent = create_deep_agent(
    ...
    context_schema=AgentState,
)
```

## Step 6: Create Tools

```python
# agent/tools.py
from langchain.tools import tool, ToolRuntime
from langchain.messages import ToolMessage
from langgraph.types import Command

@tool
def update_items(items: list, runtime: ToolRuntime) -> Command:
    """Update the items list."""
    return Command(update={
        "items": items,
        "messages": [ToolMessage(content="Updated", tool_call_id=runtime.tool_call_id)]
    })

@tool
def get_items(runtime: ToolRuntime):
    """Get the current items."""
    return runtime.state.get("items", [])
```

Register them:

```python
from tools import update_items, get_items

agent = create_deep_agent(
    tools=[update_items, get_items],
    ...
)
```

## Step 7: Use Agent State in React

```tsx
import { useAgent, CopilotChat } from "@copilotkit/react-core/v2";

function MyPage() {
  const { agent } = useAgent();
  const items = agent.state?.items || [];

  return (
    <div>
      <ul>
        {items.map(item => (
          <li key={item.id}>
            <input
              type="checkbox"
              checked={item.done}
              onChange={() => {
                const updated = items.map(i =>
                  i.id === item.id ? { ...i, done: !i.done } : i
                );
                agent.setState({ items: updated });
              }}
            />
            {item.name}
          </li>
        ))}
      </ul>
      <CopilotChat />
    </div>
  );
}
```

## Step 8: Add Generative UI (Optional)

Register components the agent can render in the chat:

```tsx
import { useComponent } from "@copilotkit/react-core/v2";
import { z } from "zod";

useComponent({
  name: "statusCard",
  description: "Show a status card with a title and message.",
  parameters: z.object({
    title: z.string(),
    message: z.string(),
    type: z.enum(["info", "success", "error"]),
  }),
  render: ({ title, message, type }) => (
    <div className={`card card-${type}`}>
      <h3>{title}</h3>
      <p>{message}</p>
    </div>
  ),
});
```

## What to Keep vs. What's Demo-Specific

**Keep (core patterns):**
- CopilotKit provider + API route
- Agent state schema + `CopilotKitMiddleware`
- Tool pattern with `Command(update={...})`
- `useAgent()` for reading/writing state
- `useComponent()` / `useFrontendTool()` / `useHumanInTheLoop()`

**Demo-specific (replace with your own):**
- Todo state schema and tools
- Demo gallery and explainer cards
- Widget renderer and chart components
- Sample data (`db.csv`)
- Skills documents
- Animated background and glassmorphism styling

## Next Steps

- [Agent State](agent-state.md) — Deep dive into state sync
- [Generative UI](generative-ui.md) — All the hooks for rendering UI
- [Agent Tools](agent-tools.md) — Building backend tools



================================================
FILE: docs/deployment.md
================================================
# Deployment

## Render

The project includes a `render.yaml` for one-click deployment to [Render](https://render.com/).

### Services

**Agent** (Python):
- Runtime: Python 3.12.6
- Build: `pip install uv && uv sync`
- Start: `uv run uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health check: `GET /health`
- Root directory: `apps/agent`

**Frontend** (Node):
- Runtime: Node 22
- Build: `corepack enable && pnpm install --no-frozen-lockfile && pnpm --filter @repo/app build`
- Start: `pnpm --filter @repo/app start`
- Health check: `GET /api/health`
- Root directory: (repo root)

### Environment Variables

| Variable | Service | Required | Notes |
|----------|---------|----------|-------|
| `OPENAI_API_KEY` | Agent | Yes | Your OpenAI API key |
| `LLM_MODEL` | Agent | No | Defaults to `gpt-5.4-2026-03-05` |
| `LANGSMITH_API_KEY` | Agent | No | For LangSmith tracing |
| `LANGGRAPH_DEPLOYMENT_URL` | Frontend | Auto | Injected from agent service via `fromService` |
| `SKIP_INSTALL_DEPS` | Frontend | No | Set to `true` to skip redundant installs |

### Auto-Scaling

Both services are configured with:
- Min instances: 1
- Max instances: 3
- Memory target: 80%
- CPU target: 70%

### Deploy

1. Fork the repository
2. Create a new **Blueprint** on Render
3. Connect your forked repo
4. Add `OPENAI_API_KEY` as a secret
5. Deploy

Render reads `render.yaml` and creates both services. The frontend automatically gets the agent URL via service discovery.

## General Deployment

For other platforms, you need to deploy two services:

### 1. Agent (Python)

```bash
cd apps/agent
pip install uv
uv sync
uv run uvicorn main:app --host 0.0.0.0 --port 8123
```

Requirements:
- Python 3.12+
- `OPENAI_API_KEY` environment variable
- Port exposed for the frontend to reach

### 2. Frontend (Node)

```bash
# From repo root
corepack enable
pnpm install
pnpm --filter @repo/app build
LANGGRAPH_DEPLOYMENT_URL=http://your-agent-host:8123 pnpm --filter @repo/app start
```

Requirements:
- Node 22+
- `LANGGRAPH_DEPLOYMENT_URL` pointing to the agent service
- Port 3000 exposed

### Health Checks

| Service | Endpoint | Expected |
|---------|----------|----------|
| Agent | `GET /health` | `{"status": "ok"}` |
| Frontend | `GET /api/health` | 200 OK |

## Docker

A Dockerfile for the frontend is available at `docker/Dockerfile.app`. The agent can be containerized with a standard Python Dockerfile using `uv`.

## Next Steps

- [Getting Started](getting-started.md) — Local development setup
- [Architecture](architecture.md) — Understand the service topology



================================================
FILE: docs/generative-ui.md
================================================
# Generative UI

Generative UI lets the agent render React components directly in the chat. Instead of responding with text, the agent can produce charts, interactive widgets, visualizations, and custom UI.

All generative UI in this project is registered in `apps/app/src/hooks/use-generative-ui-examples.tsx`.

## Hooks Overview

| Hook | Purpose |
|------|---------|
| `useComponent` | Register a named React component the agent can render with parameters |
| `useFrontendTool` | Register a tool the agent can call that runs in the browser |
| `useRenderTool` | Custom renderer for a specific backend tool |
| `useDefaultRenderTool` | Fallback renderer for any tool without a custom renderer |
| `useHumanInTheLoop` | Interactive component that pauses the agent for user input |

All hooks are imported from `@copilotkit/react-core/v2`.

## useComponent — Agent-Rendered Components

Register a React component with a name, description, Zod schema, and render function. The agent decides when to use it based on the description.

### Chart Example

```tsx
import { z } from "zod";
import { useComponent } from "@copilotkit/react-core/v2";

const PieChartProps = z.object({
  title: z.string(),
  description: z.string(),
  data: z.array(z.object({
    label: z.string(),
    value: z.number(),
  })),
});

useComponent({
  name: "pieChart",
  description: "Displays data as a pie chart.",
  parameters: PieChartProps,
  render: PieChart, // your React component
});
```

### Widget Renderer (Sandboxed HTML)

The `widgetRenderer` component renders arbitrary HTML/SVG in a sandboxed iframe. This is the most flexible generative UI — the agent writes HTML and it gets rendered with full interactivity.

```tsx
useComponent({
  name: "widgetRenderer",
  description:
    "Renders interactive HTML/SVG visualizations in a sandboxed iframe. " +
    "Use for algorithm visualizations, diagrams, interactive widgets, " +
    "simulations, math plots, and any visual explanation.",
  parameters: WidgetRendererProps, // { title, description, html }
  render: WidgetRenderer,
});
```

The iframe environment includes:

**ES Module Libraries** (use `<script type="module">` with bare imports):
- `three` — 3D graphics (`import * as THREE from "three"`)
- `gsap` — Animation (`import gsap from "gsap"`)
- `d3` — Data visualization (`import * as d3 from "d3"`)
- `chart.js/auto` — Charts

**CSS Variables** for theming (light/dark mode):
```css
var(--color-background-primary)
var(--color-background-secondary)
var(--color-text-primary)
var(--color-text-secondary)
var(--color-border-primary)
var(--font-sans)
var(--border-radius-md)
```

**Pre-built SVG Classes:**
`.c-purple`, `.c-teal`, `.c-coral`, `.c-pink`, `.c-gray`, `.c-blue`, `.c-green`, `.c-amber`, `.c-red`

## useFrontendTool — Browser-Side Actions

Register a tool that the agent can call but that executes in the browser:

```tsx
import { useFrontendTool } from "@copilotkit/react-core/v2";

useFrontendTool({
  name: "toggleTheme",
  description: "Toggle the app between light and dark mode.",
  parameters: z.object({}),
  handler: async () => {
    setTheme(theme === "dark" ? "light" : "dark");
  },
}, [theme, setTheme]);
```

The agent sees this as a callable tool. When it invokes `toggleTheme`, the handler runs in the browser.

## useRenderTool — Custom Tool Renderers

Override how a specific backend tool is displayed in the chat:

```tsx
import { useRenderTool } from "@copilotkit/react-core/v2";

useRenderTool({
  name: "plan_visualization",
  parameters: z.object({
    approach: z.string(),
    technology: z.string(),
    key_elements: z.array(z.string()),
  }),
  render: ({ status, parameters }) => (
    <PlanCard
      status={status}
      approach={parameters.approach}
      technology={parameters.technology}
      keyElements={parameters.key_elements}
    />
  ),
});
```

The `status` parameter is `"executing"` while the tool runs and `"complete"` when done.

## useDefaultRenderTool — Fallback Renderer

Handle any tool that doesn't have a custom renderer:

```tsx
import { useDefaultRenderTool } from "@copilotkit/react-core/v2";

useDefaultRenderTool({
  render: ({ name, status, parameters }) => {
    if (ignoredTools.includes(name)) return <></>;
    return <ToolReasoning name={name} status={status} args={parameters} />;
  },
});
```

## Registering Everything

Call all hooks inside a custom hook, then invoke it in your page:

```tsx
// hooks/use-generative-ui-examples.tsx
export const useGenerativeUIExamples = () => {
  useFrontendTool({ ... });
  useComponent({ ... });
  useRenderTool({ ... });
  useDefaultRenderTool({ ... });
  useHumanInTheLoop({ ... });
};

// app/page.tsx
export default function HomePage() {
  useGenerativeUIExamples();
  // ...
}
```

## Next Steps

- [Agent Tools](agent-tools.md) — Create the backend tools that drive generative UI
- [Human in the Loop](human-in-the-loop.md) — Pause the agent for user decisions



================================================
FILE: docs/getting-started.md
================================================
# Getting Started

## Clone and Install

```bash
git clone https://github.com/CopilotKit/OpenGenerativeUI.git
cd OpenGenerativeUI

# Install all dependencies and create .env
make setup
```

`make setup` runs `pnpm install` and creates `apps/agent/.env` if it doesn't exist.

## Configure Environment

Add your OpenAI API key to `apps/agent/.env`:

```bash
OPENAI_API_KEY=sk-...
```

You can also set these optional variables in the root `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_MODEL` | `gpt-5.4-2026-03-05` | LLM model for the agent |
| `RATE_LIMIT_ENABLED` | `false` | Enable per-IP rate limiting |
| `RATE_LIMIT_WINDOW_MS` | `60000` | Rate limit window (ms) |
| `RATE_LIMIT_MAX` | `40` | Max requests per window |
| `MCP_SERVER_URL` | — | Optional MCP server URL |

## Run the Project

```bash
# Start all services (frontend + agent)
make dev
```

This starts:
- **Frontend** at [http://localhost:3000](http://localhost:3000) (Next.js)
- **Agent** at [http://localhost:8123](http://localhost:8123) (FastAPI/LangGraph)

You can also start services individually:

```bash
make dev-app     # Frontend only
make dev-agent   # Agent only
make dev-mcp     # MCP server only
```

## Verify It Works

1. Open [http://localhost:3000](http://localhost:3000)
2. You should see the Open Generative UI chat interface
3. Try typing "Create a todo list for a weekend project" or click one of the demo suggestions
4. The agent should respond and you'll see generative UI rendered in the chat

## Project Scripts

```bash
make build   # Build all apps
make lint    # Lint all apps
make clean   # Clean build artifacts
make help    # Show all available commands
```

## Next Steps

- [Architecture](architecture.md) — Understand how the pieces fit together
- [Bring to Your App](bring-to-your-app.md) — Use these patterns in your own project



================================================
FILE: docs/human-in-the-loop.md
================================================
# Human in the Loop

Human-in-the-loop lets the agent pause execution and render an interactive UI that waits for user input before continuing.

## How It Works

1. The agent calls a tool (e.g., `scheduleTime`)
2. Instead of executing server-side, CopilotKit renders a React component in the chat
3. The user interacts with the component (picks an option, fills a form, etc.)
4. The user's response is sent back to the agent as the tool result
5. The agent continues with the user's choice

## useHumanInTheLoop Hook

Register a human-in-the-loop component with `useHumanInTheLoop`:

```tsx
import { z } from "zod";
import { useHumanInTheLoop } from "@copilotkit/react-core/v2";

useHumanInTheLoop({
  name: "scheduleTime",
  description: "Schedule a meeting with the user.",
  parameters: z.object({
    reasonForScheduling: z.string().describe("Reason for scheduling, very brief"),
    meetingDuration: z.number().describe("Duration in minutes"),
  }),
  render: ({ respond, status, args }) => {
    return (
      <MeetingTimePicker
        status={status}
        respond={respond}
        {...args}
      />
    );
  },
});
```

### Render Props

| Prop | Type | Description |
|------|------|-------------|
| `respond` | `(response: string) => void` | Call this with the user's response to resume the agent |
| `status` | `"executing" \| "complete"` | `"executing"` while waiting for input, `"complete"` after response |
| `args` | `object` | The parameters the agent passed when calling the tool |

## Example: Meeting Time Picker

The demo includes a `MeetingTimePicker` component that shows time slots for the user to choose from:

```tsx
// apps/app/src/components/generative-ui/meeting-time-picker.tsx

function MeetingTimePicker({ status, respond, reasonForScheduling, meetingDuration }) {
  const [confirmed, setConfirmed] = useState(false);

  const handleSelect = (slot: TimeSlot) => {
    setConfirmed(true);
    respond(`User selected: ${slot.date} at ${slot.time} for ${slot.duration}`);
  };

  const handleDecline = () => {
    setConfirmed(true);
    respond("User declined all time slots.");
  };

  if (confirmed) {
    return <div>Meeting confirmed!</div>;
  }

  return (
    <div>
      <h3>Schedule: {reasonForScheduling}</h3>
      {timeSlots.map(slot => (
        <button key={slot.id} onClick={() => handleSelect(slot)}>
          {slot.date} at {slot.time}
        </button>
      ))}
      <button onClick={handleDecline}>None of these work</button>
    </div>
  );
}
```

Key points:
- Call `respond(string)` with whatever text you want the agent to receive
- The agent treats this string as the tool's return value
- After calling `respond`, the component should show a confirmation state
- The `status` prop changes to `"complete"` once the response is sent

## Building Your Own

1. **Define parameters** — What context does the agent provide? (Zod schema)
2. **Build the component** — Render UI based on `args`, call `respond()` on user action
3. **Register with `useHumanInTheLoop`** — The agent sees it as a callable tool
4. **Agent calls it naturally** — Based on the `description`, the agent decides when to use it

The agent doesn't need any special backend tool for this — `useHumanInTheLoop` creates a frontend-only tool that the agent can call.

## Next Steps

- [Generative UI](generative-ui.md) — Other ways the agent can render UI
- [Agent Tools](agent-tools.md) — Backend tools that complement human-in-the-loop



================================================
FILE: docs/mcp-integration.md
================================================
# MCP Integration

The project includes an optional [Model Context Protocol](https://modelcontextprotocol.io/) (MCP) server that provides resources, prompts, and tools for AI assistants like Claude.

The MCP server lives in `apps/mcp/`.

## What It Provides

### Resources

| URI | Description |
|-----|-------------|
| `skills://list` | JSON array of available skill names |
| `skills://{name}` | Full text of an individual skill document |

### Prompts

| Name | Description |
|------|-------------|
| `create_widget` | Instructions for building interactive HTML widgets |
| `create_svg_diagram` | Instructions for SVG diagram generation |
| `create_visualization` | Instructions for advanced visualizations |

### Tools

| Name | Description |
|------|-------------|
| `assemble_document` | Wraps an HTML fragment with the full design system (CSS variables, SVG classes, form styles, bridge JS) |

## Running the MCP Server

```bash
# Start with hot reload (development)
make dev-mcp     # Starts on http://localhost:3100

# Or directly
cd apps/mcp && pnpm dev
```

### Environment Variables

Create `apps/mcp/.env`:

```bash
MCP_PORT=3100          # Server port
NODE_ENV=development
ALLOWED_ORIGINS=*      # CORS origins
SKILLS_DIR=./skills    # Path to skill documents
LOG_LEVEL=info
```

## Connecting to the Frontend

Set `MCP_SERVER_URL` in your environment to connect the MCP server to CopilotKit:

```bash
MCP_SERVER_URL=http://localhost:3100/mcp
```

The CopilotKit API route automatically picks this up:

```typescript
// apps/app/src/app/api/copilotkit/route.ts
new CopilotRuntime({
  agents: { default: defaultAgent },
  ...(process.env.MCP_SERVER_URL && {
    mcpApps: {
      servers: [{
        type: "http",
        url: process.env.MCP_SERVER_URL,
        serverId: "example_mcp_app",
      }],
    },
  }),
})
```

## Using with Claude Desktop

For the stdio transport (Claude Desktop integration), add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "open-generative-ui": {
      "command": "node",
      "args": ["dist/stdio.js"],
      "cwd": "/path/to/apps/mcp"
    }
  }
}
```

Build first:

```bash
cd apps/mcp && pnpm build
```

## Using with HTTP Clients (Claude Code, Cursor)

Add to your `.mcp.json`:

```json
{
  "openGenerativeUI": {
    "url": "http://localhost:3100/mcp"
  }
}
```

## Next Steps

- [Architecture](architecture.md) — How MCP fits into the overall system
- [Deployment](deployment.md) — Deploy the MCP server alongside other services



================================================
FILE: .chalk/plans/demo-gallery.md
================================================
# Demo Gallery — Component Gallery with Download

## Context

The current template system (a drawer of raw HTML strings) doesn't communicate the value of agent-generated UI. We're replacing it with a **gallery of curated, saved conversation outputs** — each item is a snapshot: **1 user message → 1 generated component**. This lets visitors immediately see what the agent produces and interact with real outputs.

Relates to issues #49, #55. Depends on #14/#42 (download/copy-as-code) for the export utilities.

### Gallery items showcase two axes:

**1. Explainers & Visualizations** — Educational/explanatory generated components (e.g. "How a Plane Flies" interactive 3D explainer, binary search step-through, solar system model, neural network forward pass animation). Demonstrates the agent's ability to generate rich, interactive educational content from a simple prompt.

**2. Custom UI & Styled Components** — Generated components matching a specific design language or brand style (e.g. Clippy-style assistant UI, Spotify-inspired music dashboard, invoice card in a specific design system, themed dashboards). Demonstrates that generated UI isn't generic — the agent can produce components that feel intentionally designed.

### Each gallery item includes:
- The original user prompt (1 message)
- The generated component output (rendered, interactive)
- Ability to **download** the generated component (via `export-utils.ts` from #14/#42)

## Layout — Variant-style (reference: variant.com)

**Current:** Chat is the main view. Template drawer slides over from right.

**New:** Inspired by variant.com — a fixed left panel with hero text + chat input, and a scrollable masonry grid of generated components filling the rest of the viewport.

```
+--------------------+--------------------------------------------+
| Logo               |                                            |
|                    |  [Card]     [Card - tall]   [Card]         |
| Endless generated  |  [Card - wide]    [Card]                  |
| UIs for your       |  [Card]     [Card]   [Card - tall]        |
| ideas, just scroll.|  [Card]     [Card - wide]                 |
|                    |  [Card - tall]   [Card]    [Card]          |
| Description text   |            ... infinite scroll ...         |
|                    |                                            |
| [Sign up] [Surprise|                                            |
|  me]               |                                            |
|                    |                                            |
| +----------------+ |                                            |
| | Chat input...  | |                                            |
| +----------------+ |                                            |
+--------------------+--------------------------------------------+
```

### Key layout properties:
- **Left panel** (~340px, fixed): Logo, hero tagline, description, CTAs ("Sign up / Sign in", "Surprise me"), and a chat input pinned to the bottom. This panel does NOT scroll.
- **Right area** (fills remaining width): Masonry grid of gallery cards that scrolls independently. Cards vary in size based on their content aspect ratio.
- **Cards**: Dark themed, rounded corners, show live interactive iframe previews of generated components. Each card has a hover overlay with download button and "Try it" action.
- **No category filter pills**: The masonry grid itself communicates variety. Items from both axes (explainers + styled UI) are interleaved.
- **Chat input**: Lives at the bottom of the left panel (not a separate side panel). Typing a prompt generates a new component that appears in the grid.
- **Dark theme**: The overall page uses a dark background to make the component previews pop.

## Files to Create

### 1. `apps/app/src/components/demo-gallery/gallery-data.ts`
Gallery item definitions. Each item is a conversation snapshot: 1 user prompt → 1 generated component.

**Interface:**
```ts
export interface GalleryItem {
  id: string;
  title: string;
  description: string;
  axis: "explainer" | "styled";  // which showcase axis
  prompt: string;                // the original user message
  html?: string;                 // generated HTML output (for live preview + download)
  component_type?: string;
  component_data?: Record<string, unknown>;
  size?: "normal" | "tall" | "wide";  // masonry size hint
}
```

**Curated items (~10), interleaved from both axes:**

*Explainers & Visualizations:*
- How a Plane Flies — interactive 3D explainer
- Binary Search — step-through visualization
- Solar System — orbiting planets
- Neural Network — animated forward pass
- Sorting Comparison — bubble sort vs quicksort

*Custom UI & Styled Components:*
- Weather Dashboard (reuse seed HTML)
- KPI Dashboard (reuse seed HTML)
- Invoice Card (reuse seed HTML)
- Pomodoro Timer
- Bike Battery Widget (like variant.com reference)

Items with pre-rendered `html` show live iframe previews. Items without show a styled placeholder with the prompt text.

### 2. `apps/app/src/components/demo-gallery/gallery-card.tsx`
Masonry card component. Dark themed, rounded corners.
- Shows live iframe preview (scaled down) of the generated component
- Hover overlay: download button (uses `export-utils.ts`), "Try it" button
- Card `size` prop controls CSS grid span (normal=1x1, tall=1x2, wide=2x1)

### 3. `apps/app/src/components/demo-gallery/index.tsx`
Main gallery layout: fixed left panel + scrollable masonry grid.
- Left panel: logo, hero text, CTAs, chat input at bottom
- Right area: CSS grid masonry of `GalleryCard` components
- No category filters — items from both axes interleaved for variety

## Files to Modify

### 4. `apps/app/src/app/page.tsx`
Major layout restructure:
- Replace current `ExampleLayout` + `CopilotChat` with the new gallery layout
- The gallery component (`demo-gallery/index.tsx`) becomes the full-page view
- Chat input is embedded in the left panel, not a separate component
- "Try it" on a card sends the prompt to the agent and scrolls to / highlights the new output
- "Surprise me" button picks a random prompt from gallery data and sends it

### 5. `apps/app/src/components/template-library/seed-templates.ts`
Keep this file — the HTML strings are reused by `gallery-data.ts` for items that have live previews. Import from here rather than duplicating.

### 6. `apps/app/src/hooks/use-example-suggestions.tsx`
May be replaced or simplified — the gallery itself serves as the suggestion surface now.

## Files to Remove

### 7. `apps/app/src/components/template-library/index.tsx` and `template-card.tsx`
The template drawer is replaced by the gallery. `save-template-overlay.tsx` stays (it serves the in-chat widget interaction and now includes download/copy buttons from #14/#42).

## Dependencies

### Download/export (prerequisite — issues #14/#42)
The gallery cards need download buttons. The `export-utils.ts` module (from the download PR) provides `assembleStandaloneHtml`, `triggerDownload`, and `slugify`. The gallery card hover overlay will import these directly.

### Sending messages programmatically
Need to verify the CopilotKit v2 API for programmatic message sending. Options:
1. `agent.sendMessage(text)` — if available in v2
2. `agent.addMessage({ role: "user", content: text }) + agent.runAgent()`
3. Fallback: programmatically set textarea value and dispatch submit

## Implementation Order

1. **(Prerequisite)** Land download/copy-as-code PR (#14/#42) — provides `export-utils.ts`
2. Create `gallery-data.ts` with curated items from both axes
3. Create `gallery-card.tsx` — dark card with iframe preview + hover overlay
4. Create `demo-gallery/index.tsx` — left panel + masonry grid layout
5. Restructure `page.tsx` — replace current layout with gallery
6. Wire up "Try it" → send prompt to agent
7. Wire up "Surprise me" → random prompt
8. Wire up download button on cards (reuse `export-utils.ts`)
9. Clean up old template drawer files

## Verification

1. `pnpm dev:app` — app builds and renders gallery as default view
2. Gallery shows masonry grid of ~10 cards with live iframe previews
3. Left panel has hero text, CTAs, and chat input
4. Hovering a card shows download + "Try it" overlay
5. Clicking "Try it" sends the prompt and generates a new component
6. Download button produces a standalone `.html` file with working animations
7. "Surprise me" picks a random prompt
8. Dark theme looks clean, cards pop against background



================================================
FILE: .chalk/reviews/sessions/open-generative-ui/handoff.md
================================================
# Handoff

## Scope
- Item: open-generative-ui (all changes since initial commit `50d90b3`)
- Goal: Transform the app from a todo-list demo into a generative UI showcase with CopilotKit branding, widget rendering, and polished UX

## What Changed
- Rewrote README to describe generative UI capabilities instead of todo list
- Added CopilotKit brand design system: CSS custom properties, glassmorphism, animated blob background, CTA banner
- Replaced todo-list canvas with chat-only layout (removed `example-canvas/` entirely)
- Built `WidgetRenderer` component: sandboxed iframe renderer with injected theme CSS, SVG pre-built classes, form styles, bridge JS (sendPrompt, openLink, auto-resize), loading skeleton with animated phrases
- Added `ExplainerCardsPortal`: DOM-portal component that injects explainer cards into CopilotKit's welcome screen via MutationObserver
- Removed `mode-toggle.tsx` (Chat/Tasks toggle), `headless-chat.tsx`, and duplicate canvas components
- Updated `ExampleLayout` to single-pane chat-only layout
- Added welcome message and prompt suggestions (binary search, BFS vs DFS, 3D sphere)
- Loaded Plus Jakarta Sans from Google Fonts in layout `<head>`
- Removed unused skill files (`skills/` directory: agent-skills-vol2, master-agent-playbook, renderer-implementation-guide, svg-diagram-skill)

## Files Changed
- README.md (rewritten)
- apps/app/src/app/globals.css (+601 lines of brand CSS)
- apps/app/src/app/layout.tsx (Google Fonts, cleanup)
- apps/app/src/app/page.tsx (new shell with CTA banner, blob bg)
- apps/app/src/components/example-canvas/index.tsx (deleted)
- apps/app/src/components/example-canvas/todo-card.tsx (deleted)
- apps/app/src/components/example-canvas/todo-column.tsx (deleted)
- apps/app/src/components/example-canvas/todo-list.tsx (deleted)
- apps/app/src/components/example-layout/index.tsx (simplified to chat-only)
- apps/app/src/components/example-layout/mode-toggle.tsx (deleted)
- apps/app/src/components/explainer-cards.tsx (new)
- apps/app/src/components/generative-ui/widget-renderer.tsx (heavily expanded)
- apps/app/src/components/headless-chat.tsx (deleted)
- apps/app/src/hooks/use-example-suggestions.tsx (updated suggestions)
- skills/agent-skills-vol2.txt (deleted)
- skills/master-agent-playbook.txt (deleted)
- skills/renderer-implementation-guide.txt (deleted)
- skills/svg-diagram-skill.txt (deleted)

## Risk Areas
- `widget-renderer.tsx` uses `allow-same-origin` in sandbox, which combined with `allow-scripts` could allow iframe to access parent if CSP is misconfigured
- `ExplainerCardsPortal` relies on CopilotKit internal DOM structure (`data-testid="copilot-welcome-screen"`, `.children[0]`, `.lastElementChild`) — fragile across CopilotKit version upgrades
- Lint errors: 2 `setState` inside `useEffect` calls in `widget-renderer.tsx` (lines 414 and 457)
- Lint warning: unused `description` destructured variable in `WidgetRenderer` (line 424)
- Lint warning: custom font loaded outside `_document.js` (Next.js warning in layout.tsx)
- `MutationObserver` on `document.body` with `{ childList: true, subtree: true }` in explainer-cards — performance concern on heavy DOM mutation
- CTA banner links to `https://github.com/CopilotKit/OpenGenerativeUI.git` — `.git` suffix in a browser URL may not resolve correctly
- Hardcoded inline styles mixed with Tailwind and CSS custom properties across page.tsx — inconsistent styling approach

## Commands Run
- `pnpm build`: PASS (compiled successfully, all pages generated)
- `pnpm lint`: FAIL (2 errors, 2 warnings — see risk areas above)

## Known Gaps
- No tests exist for any components
- No Python agent changes reviewed (agent code not changed in this diff)
- Dark mode not validated visually
- Mobile responsiveness not validated
- Accessibility not audited (no ARIA labels on explainer cards, CTA banner)

## Suggested Focus For Reviewers
1. **Security**: `sandbox="allow-scripts allow-same-origin"` on widget iframe — evaluate XSS risk
2. **Lint errors**: `setState` in `useEffect` in `widget-renderer.tsx` — these are flagged as errors, not warnings
3. **Fragile DOM coupling**: `ExplainerCardsPortal` depends on CopilotKit internal DOM structure
4. **GitHub link**: CTA banner `.git` URL suffix
5. **Unused variable**: `description` prop destructured but unused in `WidgetRenderer`
6. **CSS architecture**: Large globals.css with mixed design tokens — some are duplicated (e.g., `--text-primary` vs `--color-text-primary`)



================================================
FILE: .chalk/reviews/sessions/open-generative-ui/self.findings.md
================================================
# Chalk Agent Self-Review Findings

> **Context**: This is a starter/demo repo intended as a 1-day showcase for CopilotKit + LangGraph generative UI. Many findings (security hardening, CSS consolidation, accessibility) are acceptable tradeoffs for a quick demo but should be addressed before any production use.

## Verdict

- Block merge: no
- Blocking findings: P0=1, P1=2

## Findings


| ID  | Severity | Category        | File:Line                   | Status | Issue                                                                                                                                                                                                                                                   | Failure mode                                                                                                                                  | Suggested fix                                                                                                                                                                                                                                                                    | Confidence |
| --- | -------- | --------------- | --------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| F01 | P0       | Security        | widget-renderer.tsx:523     | Open   | `sandbox="allow-scripts allow-same-origin"` allows the iframe to access `window.parent` and all parent DOM/cookies. The CSP mitigates remote script loading, but agent-generated HTML with inline scripts has full same-origin access to the host page. | XSS via agent-generated content — malicious or hallucinated HTML could read/modify parent page state, steal cookies, or call CopilotKit APIs. | Remove `allow-same-origin` from the sandbox. The iframe only needs `allow-scripts`. The `postMessage` bridge already works cross-origin. If `allow-same-origin` is truly required (e.g., for CDN fetches), tighten CSP `connect-src` and document the tradeoff.                  | High       |
| F02 | P1       | Correctness     | widget-renderer.tsx:457     | Open   | `setLoaded(false)` and `setHeight(0)` inside `useEffect` body (not in a callback or cleanup). ESLint flags this as `react-hooks/set-state-in-effect` — it triggers a synchronous cascading render during commit phase.                                  | Potential flicker, double-render on every HTML change. Lint CI fails (2 errors).                                                              | Move the state resets into a `flushSync`-wrapped block, or restructure: set `loaded`/`height` as derived state from `committedHtmlRef` comparison, or use `useReducer` to batch the iframe-reset action atomically. At minimum, the lint errors must be resolved for CI to pass. | High       |
| F03 | P1       | Correctness     | widget-renderer.tsx:414     | Open   | `setIndex(0)` in `useLoadingPhrase` effect body — same ESLint rule violation. Less impactful than F02 but still a lint error that blocks CI.                                                                                                            | Lint failure.                                                                                                                                 | Initialise `index` to 0 via the `useState` initializer and rely on the dependency array re-creating the interval. Remove the explicit `setIndex(0)` call.                                                                                                                        | High       |
| F04 | P2       | Maintainability | widget-renderer.tsx:424     | Open   | `description` is destructured from props but never used. ESLint warning (`@typescript-eslint/no-unused-vars`).                                                                                                                                          | Lint warning; dead parameter bloats the component signature.                                                                                  | Either use `description` (e.g., as `aria-describedby` text or a visible subtitle) or remove it from the destructure: `{ title, html }`. If the Zod schema still exports it for the agent contract, that's fine — just don't destructure it in the component.                     | High       |
| F05 | P2       | Fragility       | explainer-cards.tsx:108-118 | Open   | `ExplainerCardsPortal` reaches into CopilotKit's internal DOM via `welcomeScreen.children[0]` and `.lastElementChild`. No guard for structural changes.                                                                                                 | Cards silently disappear or render in the wrong location after a CopilotKit upgrade.                                                          | Add defensive checks: verify `mainContent` has the expected role/testid before inserting. Consider a comment with the CopilotKit version this was tested against. Alternatively, use a CopilotKit-provided extension point if one exists.                                        | Medium     |
| F06 | P2       | Fragility       | explainer-cards.tsx:141     | Open   | `MutationObserver` on `document.body` with `{ childList: true, subtree: true }` fires on every DOM mutation in the entire app.                                                                                                                          | Performance degradation on pages with frequent DOM updates (e.g., during agent streaming).                                                    | Narrow the observer scope: observe only the CopilotKit container element (e.g., `[data-copilotkit]`) instead of `document.body`. Add a debounce or `requestIdleCallback` to the callback.                                                                                        | Medium     |
| F07 | P2       | Bug             | page.tsx:62                 | Fixed  | CTA "Get started" link points to `https://github.com/CopilotKit/OpenGenerativeUI.git` — the `.git` suffix causes GitHub to serve a redirect or git protocol response, not the repo page.                                                                | Users clicking "Get started" may see an error or unexpected download prompt.                                                                  | Remove `.git` suffix: `https://github.com/CopilotKit/OpenGenerativeUI`                                                                                                                                                                                                           | High       |
| F08 | P2       | Consistency     | globals.css                 | Open   | Duplicate design token namespaces: `--text-primary` vs `--color-text-primary`, `--border-default` vs `--color-border`, `--surface-primary` vs `--color-container`. Both sets are used across different components.                                      | Confusion about which token to use; risk of visual inconsistency when one set is updated but not the other.                                   | Consolidate to a single namespace. Either alias one to the other or migrate all usages to one convention.                                                                                                                                                                        | Medium     |
| F09 | P3       | Best Practice   | layout.tsx:12-17            | Open   | Google Fonts loaded via `<link>` in a `<head>` tag inside the layout body component. Next.js warns about custom fonts not in `_document.js`. Next.js 16 recommends `next/font` for self-hosted, optimized font loading.                                 | Render-blocking font request on every page load; FOUT (flash of unstyled text). Lint warning.                                                 | Use `next/font/google` to load Plus Jakarta Sans. This self-hosts the font, eliminates the external request, and removes the lint warning.                                                                                                                                       | High       |
| F10 | P3       | Style           | page.tsx                    | Open   | Inline `style={{}}` objects mixed with Tailwind classes and CSS custom property references in the same elements. Three different styling approaches in one file.                                                                                        | Hard to maintain; developers must check three places to understand an element's appearance.                                                   | Not blocking — but consider migrating inline styles to Tailwind utilities or CSS classes in `globals.css` for consistency.                                                                                                                                                       | Low        |
| F11 | P3       | Accessibility   | explainer-cards.tsx         | Open   | Explainer cards have no semantic landmark, no heading hierarchy, and icon SVGs lack `aria-hidden="true"`.                                                                                                                                               | Screen readers will announce raw SVG path data. Cards are invisible to assistive technology structure.                                        | Add `aria-hidden="true"` to decorative SVGs. Wrap cards in a `<section>` with an appropriate heading or `aria-label`.                                                                                                                                                            | Medium     |
| F12 | P3       | Accessibility   | page.tsx:50-54              | Open   | CTA banner SVG icon has no `aria-hidden` or accessible label. The `<a>` link has no `aria-label` beyond its text content.                                                                                                                               | Minor — text content "Get started" is sufficient for the link, but the decorative SVG may be announced.                                       | Add `aria-hidden="true"` to the banner SVG.                                                                                                                                                                                                                                      | Low        |


## Testing Gaps

- No unit or integration tests exist for any component
- Widget renderer iframe communication not tested (postMessage, resize observer)
- Dark mode appearance not validated
- Mobile responsive behavior not validated
- `ExplainerCardsPortal` DOM injection not tested against different CopilotKit versions

## Open Questions

- Is `allow-same-origin` on the iframe sandbox intentional? What breaks if it's removed?
- Should the CTA banner link to this specific repo or to the CopilotKit docs?
- Is the `description` prop on `WidgetRenderer` intended for future use, or was it accidentally left in?




================================================
FILE: .github/workflows/ci.yml
================================================
name: CI

on:
  push:
    branches: main
  pull_request:
    branches: main
  schedule:
    - cron: "0 0 * * *" # Run daily at midnight UTC

jobs:
  smoke:
    name: Smoke / ${{ matrix.os }} / Node ${{ matrix.node }}
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        node: [22, 24]

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ matrix.node }}

      - name: Install pnpm
        uses: pnpm/action-setup@v4

      - name: Install dependencies (monorepo)
        run: pnpm install

      - name: Build all apps
        run: pnpm build

      - name: Create empty .env file
        run: touch .env

      - name: Test frontend startup (Linux/macOS)
        if: runner.os != 'Windows'
        run: |
          # Start the Next.js frontend in background
          pnpm --filter app start &
          FRONTEND_PID=$!

          # Wait for frontend to start (max 30 seconds)
          timeout=30
          elapsed=0
          started=false

          while [ $elapsed -lt $timeout ] && [ "$started" = false ]; do
            if curl -s http://localhost:3000 > /dev/null 2>&1; then
              started=true
              echo "✅ Frontend started successfully"
            else
              sleep 1
              elapsed=$((elapsed + 1))
            fi
          done

          # Clean up background process (ignore SIGTERM exit code from pnpm)
          kill $FRONTEND_PID 2>/dev/null || true
          wait $FRONTEND_PID 2>/dev/null || true

          if [ "$started" = false ]; then
            echo "❌ Frontend failed to start within 30 seconds"
            exit 1
          fi
        shell: bash

      - name: Test frontend startup (Windows)
        if: runner.os == 'Windows'
        run: |
          # Start the Next.js frontend in background
          pnpm --filter app start &

          # Wait for frontend to start (max 30 seconds)
          $timeout = 30
          $elapsed = 0
          $started = $false

          while ($elapsed -lt $timeout -and -not $started) {
            try {
              $response = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 1 -ErrorAction SilentlyContinue
              if ($response.StatusCode -eq 200) {
                $started = $true
                Write-Host "✅ Frontend started successfully"
              }
            } catch {
              Start-Sleep -Seconds 1
              $elapsed++
            }
          }

          if (-not $started) {
            Write-Host "❌ Frontend failed to start within 30 seconds"
            exit 1
          }
        shell: pwsh

  lint:
    name: Lint
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 22

      - name: Install pnpm
        uses: pnpm/action-setup@v4

      - name: Install dependencies
        run: pnpm install

      - name: Run linting
        run: pnpm lint

  notify-slack:
    name: Notify Slack on Failure
    runs-on: ubuntu-latest
    needs: [smoke, lint]
    if: |
      failure() &&
      github.event_name == 'schedule'
    steps:
      - name: Notify Slack
        uses: slackapi/slack-github-action@v2.1.0
        with:
          webhook: ${{ secrets.SLACK_WEBHOOK_URL }}
          webhook-type: incoming-webhook
          payload: |
            {
              "text": ":warning: *Smoke test failed for `with-langgraph-python` :warning:.*",
              "blocks": [
                {
                  "type": "section",
                  "text": {
                    "type": "mrkdwn",
                    "text": ":warning: *Smoke test failed for <https://github.com/copilotkit/with-langgraph-python|with-langgraph-python> :warning:*\n\n<${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}|View run details>"
                  }
                }
              ]
            }


