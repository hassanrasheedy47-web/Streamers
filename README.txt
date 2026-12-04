BADBOY TV — AI FIX (Vercel)

Files:
- index.html: updated BADBOY TV website with AI requests sent to /api/ai
- api/ai.js: secure Vercel serverless function; reads the Gemini key from an environment variable
- vercel.json: Vercel function configuration

SETUP:
1. Replace your website's existing index.html with this index.html.
2. Add the api folder and vercel.json to the same project root (next to index.html).
3. In Vercel, open your project: Settings > Environment Variables.
4. Add GEMINI_API_KEY and paste a NEW Gemini API key as its value.
5. Save, then redeploy the project.
6. Test BADBOY AI on the deployed website.

Optional:
- Add GEMINI_MODEL = gemini-3.5-flash-lite only if you want to set the model explicitly. The function already defaults to this model.

SECURITY:
The previously embedded key should be considered exposed. Revoke/delete it in Google AI Studio and create a replacement. Do not put the new key in index.html or share it in chat. The key must exist only as the Vercel environment variable.
