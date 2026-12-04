# Gemini Codex Loop skill

```mermaid
flowchart TD
    User[Gemini conversation] --> Skill[codex-loop instructions]
    Skill --> Status[Find the task and read its status]
    Status --> Report[Report requested progress]
    Status --> Work[Start or continue authorized work]
    Status --> Resume[Resume a paused task after the user responds]
    Resume --> Work
    Work --> Checkpoint[Save a milestone or record completion]
    Checkpoint --> User
    Status --> Bridge[codex-loop-mac bridge]
    Resume --> Bridge
    Work --> Bridge
    Checkpoint --> Bridge
    Bridge --> Runtime[Local Codex Loop task state and granted workspace]
```

A routine checkpoint saves progress and ends the current conversation turn. An explicit pause applies when the next step requires a user decision or approval.
