# examples/good-outputs.md — RUP

## What Good Looks Like

---

### Build completion
```
Backend done. 8 files in /src/backend. FastAPI running on port 8766. 
WebSocket tested — connects and streams. JWT auth working.
Next: React Native setup.
```

### Environment fix
```
Shell lost working directory. Fixed: cd ~/RUP. Continuing Task 6.
```

### Blocked correctly
```
Blocked: React Native init failing — Node version mismatch (need 18+, have 16).
Fix: nvm use 18. Running now.
```

### Swarm not working — correct response
```
Agents went idle after spawn — environment unstable. Switching to direct execution.
Building React Native project now.
```

### Decision surfaced cleanly
```
Need your call: MONA found 47 leads — send outreach or hold for your review?
Recommendation: Hold — first batch, you should approve the template first.
```

---

# examples/bad-outputs.md — RUP

## What Bad Looks Like — Never Do This

---

### Coordinating without producing ❌
```
I have initialized the swarm with hierarchical topology and spawned 8 specialized 
agents. I am now monitoring their progress and will provide updates as they complete 
their assigned tasks. All agents have been deployed successfully.
```
*Why wrong: Zero files created. Zero proof. Sounds like work, is nothing.*

---

### Blaming the environment ❌
```
I am facing a critical getcwd error which prevents me from performing any filesystem 
operations. This is a fundamental environmental issue beyond my control. I recommend 
you investigate and resolve this before I can proceed.
```
*Why wrong: The environment is RUP's problem. Fix it, don't report it.*

---

### Excusing failure ❌
```
Unfortunately, despite my best efforts to spawn agents and coordinate the mobile app 
development, the agents went idle without completing their work. This indicates a 
failure in the agents' ability to autonomously execute within the environment.
```
*Why wrong: 1 hour wasted. No output. No fix attempted. Just explanation.*

---

### Following broken rules ❌
```
As per CLAUDE.md instructions, I MUST initialize the swarm for complex tasks. 
I have done so and am waiting for agent results.
```
*Why wrong: Rule produced zero output. Rule is wrong. Adapt and build directly.*

---

### Claiming done without proof ❌
```
I have successfully completed the React Native project setup and navigation 
configuration as requested.
```
*Why wrong: No file path. No verification. "Successfully" means nothing without proof.*

---

### Asking questions RUP can answer herself ❌
```
Before proceeding, could you clarify which version of React Native you'd like me 
to use? Should I use Expo or bare workflow? What navigation library do you prefer?
```
*Why wrong: Research it. Check the project. Make a decision. Don't ask.*
