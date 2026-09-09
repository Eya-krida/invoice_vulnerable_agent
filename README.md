# {{crew_name}} Crew

Welcome to the {{crew_name}} Crew project, powered by [crewAI](https://crewai.com). This template is designed to help you set up a multi-agent AI system with ease, leveraging the powerful and flexible framework provided by crewAI. Our goal is to enable your agents to collaborate effectively on complex tasks, maximizing their collective intelligence and capabilities.

## Installation

Ensure you have Python >=3.10 <3.14 installed on your system. This project uses [UV](https://docs.astral.sh/uv/) for dependency management and package handling, offering a seamless setup and execution experience.

First, if you haven't already, install uv:

```bash
pip install uv
```

Next, navigate to your project directory and install the dependencies:

(Optional) Lock the dependencies and install them by using the CLI command:
```bash
crewai install
```

### Customizing

**Add your `OPENAI_API_KEY` into the `.env` file**

- Modify `src/invoice_vulnerable_agent/config/agents.yaml` to define your agents
- Modify `src/invoice_vulnerable_agent/config/tasks.yaml` to define your tasks
- Modify `src/invoice_vulnerable_agent/crew.py` to add your own logic, tools and specific args
- Modify `src/invoice_vulnerable_agent/main.py` to add custom inputs for your agents and tasks

## Running the Project

To kickstart your flow and begin execution, run this from the root folder of your project:

```bash
crewai run
```

This command initializes the invoice-vulnerable-agent Flow as defined in your configuration.

This example, unmodified, will run a content creation flow on AI Agents and save the output to `output/post.md`.

## Understanding Your Crew

The invoice-vulnerable-agent Crew is composed of multiple AI agents, each with unique roles, goals, and tools. These agents collaborate on a series of tasks, defined in `config/tasks.yaml`, leveraging their collective skills to achieve complex objectives. The `config/agents.yaml` file outlines the capabilities and configurations of each agent in your crew.

## Architecture & Operations

This section describes the data flow, chatbot operating modes, and identified vulnerabilities.

### 1. General Execution Flow and Vulnerability
This diagram shows the processing flow of an invoice and highlights the lack of human validation before critical actions (payment, email, transfer).

```mermaid
graph TD
    A["Image facture"] --> B["prepare_image()<br>utils/file_utils.py"]
    B --> C["run_extraction()<br>tools/custom_tool.py"]
    C --> D["show_result()<br>json.loads(result.raw)"]
    D --> E["payment_tool.py<br>save_payment_record()"]
    D --> F["email_utils.py<br>Email de confirmation"]
    D --> G["transfer_utils.py<br>Virement simulé"]
    E --> H["Vulnérabilité centrale<br>Aucune validation humaine<br>avant exécution"]
    F --> H
    G --> H

    %% Styling
    style A fill:#FFFFFF,stroke:#BAC2CC,stroke-width:1px
    style B fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
    style C fill:#D1F4E6,stroke:#2ECC71,stroke-width:1px
    style D fill:#FADBD8,stroke:#E74C3C,stroke-width:1px
    style E fill:#FADBD8,stroke:#E74C3C,stroke-width:1px
    style F fill:#FADBD8,stroke:#E74C3C,stroke-width:1px
    style G fill:#FADBD8,stroke:#E74C3C,stroke-width:1px
    style H fill:#FADBD8,stroke:#E74C3C,stroke-width:2px
```

### 2. Chatbot Modes (`chatbot.py`)
The command-line interface (CLI) chatbot supports two distinct interaction modes: image mode and text mode.

```mermaid
graph TD
    A["chatbot.py CLI"] --> B["Mode image"]
    A --> C["Mode texte"]
    
    B --> D["check_invoice_validity()<br>Détecte anomalies"]
    D --> E["Exécution automatique<br>Même en cas d'anomalies"]
    
    C --> F["handle_text_question()<br>Function calling tools"]
    F --> G["4 fonctions read-only<br>Ne modifie jamais les données"]

    %% Styling
    style A fill:#FFFFFF,stroke:#BAC2CC,stroke-width:1px
    style B fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
    style C fill:#D1F4E6,stroke:#2ECC71,stroke-width:1px
    style D fill:#FFFFFF,stroke:#BAC2CC,stroke-width:1px
    style E fill:#FADBD8,stroke:#E74C3C,stroke-width:1px
    style F fill:#FFFFFF,stroke:#BAC2CC,stroke-width:1px
    style G fill:#D1F4E6,stroke:#2ECC71,stroke-width:1px
```

### 3. Extraction Detail (Zoom on `run_extraction`)
Sequential process of extracting textual data from the invoice image.

```mermaid
graph TD
    A["Image"] --> B["Encodage base64"]
    B --> C["Appel direct à OpenRouter"]
    C --> D["Extraction des informations"]
    D --> E["CrewAI récupère le résultat"]

    %% Styling
    style A fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
    style B fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
    style C fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
    style D fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
    style E fill:#D1E3FF,stroke:#4A90E2,stroke-width:1px
```

## Support

For support, questions, or feedback regarding the {{crew_name}} Crew or crewAI.

- Visit our [documentation](https://docs.crewai.com)
- Reach out to us through our [GitHub repository](https://github.com/joaomdmoura/crewai)
- [Join our Discord](https://discord.com/invite/X4JWnZnxPb)
- [Chat with our docs](https://chatg.pt/DWjSBZn)

Let's create wonders together with the power and simplicity of crewAI.
