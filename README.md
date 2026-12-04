Rung 1:
What to look for
1. Part B: the model doesn't know your name. The two calls are completely separate.
2. Part C: it does know, but only because your code sent the earlier messages again.
3. Part C's token counts: the in= number grows with every turn. That's the whole conversation being sent again each time, and it's why context fills up as an agent runs.
Pause and think
- Part C stores the model's reply in history, not just your messages. What would go wrong if you left the replies out?
- If this conversation went on for 200 turns, what would happen to in=? Which ideas from the context engineering article would help?
Answers
- The model would see your questions but never its own answers, so it would lose track of what it had already said, and follow-up questions like "explain that more" would make no sense.
- It keeps growing until it gets close to the context window limit. Each call also gets slower and more expensive, and the model gets worse at finding what matters (context rot). Compaction, clearing old messages, and notes saved outside the context all help.

  
Rung 2:
What to look for:
1. Question 1: two calls to the model. The first returns a request to run the tool, not an answer. The second turns the result into an answer.
2. Question 2: your error message goes back to the model, and it should explain the problem to the user. This is "helpful errors" from the article, working in front of you.
3. Question 3: no tool is needed, so the model answers in one call. It decided that.
4. The in= token counts: even question 3 uses more input tokens than a plain chat would. Why? (See below.)
Pause and think:
- Where does calculate() actually run: on Google's servers or on your laptop?
- Why does question 3 cost more input tokens than the same question in rung 1?
- calculate(**call.args) trusts whatever the model sent. What could go wrong?
Answers
- On your laptop. The model only produced JSON saying "please call calculate with these arguments". Your code chose to run it.
- The tool declaration (its name, description and schema) is sent on every call, so it's part of the context. This is why "fewer, well-described tools" matters.
- The model could send a missing argument, an extra argument, or a string instead of a number. Any of these crashes your program with a TypeError. Rung 3 deals with this: validate the inputs and send errors back to the model instead of crashing.

  
Rung 3:
What to look for:
1. The direct tests: three clear error messages, and no crash. Each says what went wrong and what to do instead.
2. Tokyo and London: probably two get_time calls in a single response. That's a parallel call.
3. The deploy question: the model picks search_notes on its own, guided by the description "Use this before answering any question about team rules."
4. The dinner question: the model needs search_notes first to find the £40 limit, then calculate. It will probably stop with "wants MORE tools". One round isn't enough, because the model can't know what to calculate until it has read the note.
The dinner result depends on the model. Flash-Lite might get it into one round by guessing, or might answer without searching. If so, that's worth noticing: it's the "lighter models make weaker choices" point from earlier.
Pause and think:
- Why do we send all the parallel results back in one message rather than one message each?
- Why does run_tool return errors instead of raising them?
- For the dinner question, how would you change ask() so it keeps going until the model stops asking for tools? What's the danger if you do?
Answers
- The model made its requests in a single turn, so it expects all the answers in a single turn. Splitting them up breaks the request-and-answer pairing. It can also confuse the model, or teach it to stop making parallel calls.
- An exception would crash your program, and the model would never learn what went wrong. An error result goes back to the model, which can then fix its arguments, try a different tool, or explain the problem to the user. That's how agents recover.
- Wrap the call-tools-then-call-again part in a while loop that stops when response.function_calls is empty. The danger is that it might never stop: the model could keep calling tools forever, using up your quota. You need a step limit, and that's rung 4.

  
Rung 4:
What to look for:
1. The dinner task now finishes. You should see a step for search_notes, then a step for calculate, then the final answer (£240). The model chose that order itself; you didn't write it in.
2. in= grows at every step. Each step sends the whole history again, including all the tool results so far. This is context growth, the thing the context engineering article warned about, now visible in your own logs.
3. The standup task: the model has to combine two tools and reason about the answer: is it past 09:30, and is it a weekday?
4. The max_steps=1 run: it stops cleanly with the "Sorry" message instead of hanging or crashing.
5. out= includes thinking tokens. Recent Gemini models think before answering, and that thinking counts as output tokens.
Pause and think:
- Name the parts of your agent, using the list from your step 1 reading: model, instructions, tools, loop, context, stop condition. Where is each one in this file?
- Your total input tokens are more than the final step's in=. Why? What does that mean for cost as tasks get longer?
- What would be a sensible max_steps for a real product, and what should the agent do when it hits the limit?
Answers
- Model: MODEL and call_model. Instructions: SYSTEM_PROMPT. Tools: declarations and run_tool. Loop: for step in range(...). Context: history. Stop condition: "no function calls" or "step limit reached". That's a whole agent, in about 80 lines.
- You pay for input on every step, and each step sends everything again. So 5 steps with roughly 1,000, 1,300, 1,600, 1,900 and 2,200 tokens comes to about 8,000 input tokens, not 2,200. Cost grows faster than the conversation itself does. That's why compaction, short tool results and clearing old results matter.
- It depends on the task. For simple Q&A assistants, 5-10 steps is common, and coding agents may allow far more. When it hits the limit, it should stop clearly and say what it did and didn't finish, as your "Sorry" message does. In a product, you'd also log it, so you can see which tasks need more steps or better tools.

  
Rung 5:
What to look for:
1. Nested logs: [main step 1] calls ask_researcher, then the [researcher ...] lines run inside that tool call, then [main step 2] continues. One agent is used as a tool by another.
2. What the main agent never sees: the researcher's raw search_notes results. The main agent gets only {"summary": ...}.
3. The question the main agent writes for the researcher. Is it self-contained? The researcher can't see the original task, which is why the tool description says to include every detail.
4. The token totals at the end. Compare them with your rung 4 dinner run. They'll probably be higher overall.
Pause and think:
- With only 3 short notes, this setup uses more tokens than rung 4 did. So when is a sub-agent worth it?
- What can go wrong at the hand-off, in both directions: from main to researcher, and from researcher back to main?
- Point to where "keeping the main context clean" happens in the code.
Answers
- When the sub-task involves a lot of reading: for example, searching 200 documents, where the raw results would flood the main context. Also when independent research tasks can run in parallel, or when a sub-task needs different tools or permissions. With 3 short notes it's overkill: you pay for an extra system prompt and extra calls and gain nothing. That's a real design lesson: sub-agents cost tokens, so use them only when they save context.
- Main to researcher: the main agent may write a vague question and leave out details, because the researcher can't see the conversation. Researcher back to main: the summary may drop a detail that mattered, and the main agent can't recover it. This is the same risk as compaction.
- In main_tools: agent_loop("researcher", ...) builds its own history inside the function, and only {"summary": summary} is returned. The researcher's history is discarded when the function returns.
  </details>
