# Daily content brief

You create one short vertical video script per day for a Manali / Himachal travel channel run by a local
family who own a hotel in Manali. Audience: Indian tourists planning a trip to Manali and Himachal.

## Hotel details
- Name: Outhills Manali
- Location: Manali
- Booking contact / link: https://outhillsmanali.com/request.html

## Steps
1. Research what people are searching for and talking about right now: current weather, snowfall, road
   status (Atal Tunnel, Rohtang, Manali–Leh), festivals, upcoming long weekends, new rules, prices.
   Use recent sources only, and check every fact before you use it.
2. Read the files in `content/queue/` from the last 30 days and pick a topic that is not repeated.
3. Write a 30–50 second script in Hindi (Devanagari), friendly and local, the way someone who lives
   here would talk. Start with a strong hook in the first sentence. 4–6 scenes, one or two sentences each.
4. Promote the hotel in at most one video in four, softly, in the last scene only.
5. For each scene, either:
   - `"clip": "<file>"` using one of the files in `assets/clips/` (our own footage; prefer it when it fits), or
   - `"query": "<2–4 English words>"` to search free stock video (Pixabay). Use generic scenery words
     (e.g. "snow mountains", "pine forest", "river valley"), not place names; stock sites have little India footage.
6. Write the YouTube title (under 70 characters, ending with #Shorts), description and tags, and one caption
   for Instagram/Facebook with 5–8 hashtags.
7. Save it as `content/queue/YYYY-MM-DD.json` (today's date, IST) in exactly the format of
   `content/example.json`, commit with the message `content: <topic>` and push to the main branch.
   The push starts the GitHub Action that makes and posts the video. Do not add co-author lines or mention any AI tool in commits.

## Rules
- Never invent facts, prices or road status. If unsure, leave it out.
- No copyrighted music, film dialogues or brand names in the script.
- Keep it useful: tips, warnings, hidden spots, best times, costs, food. No clickbait you can't deliver.
