import Anthropic from '@anthropic-ai/sdk';

// Default to Claude Opus 4.8 — the most capable Opus-tier model, and a strong
// default for careful rewriting. Override with NORMALIZER_MODEL if desired.
const MODEL = process.env.NORMALIZER_MODEL || 'claude-opus-4-8';

const client = new Anthropic(); // reads ANTHROPIC_API_KEY from the environment

const SEVERITY = ['Critical', 'High', 'Medium', 'Low', 'Informational'];

// Structured-output schema. Every object sets additionalProperties:false and
// lists its required keys, as the structured-outputs feature requires.
const OUTPUT_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  properties: {
    report_title: { type: 'string', description: 'A short plain-English title for this report.' },
    executive_summary: {
      type: 'string',
      description: 'A few sentences a non-technical manager can understand: what was tested and the headline result.',
    },
    overall_risk: { type: 'string', enum: SEVERITY },
    overall_risk_rationale: {
      type: 'string',
      description: 'One or two plain sentences explaining why the overall risk was rated this way.',
    },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        properties: {
          technical_title: { type: 'string', description: 'The original/technical name of the issue.' },
          plain_title: { type: 'string', description: 'The same issue named in everyday language.' },
          severity: { type: 'string', enum: SEVERITY },
          what_it_means: { type: 'string', description: 'What the issue actually is, in plain English, no jargon.' },
          why_it_matters: { type: 'string', description: 'The real-world business/personal impact if exploited.' },
          analogy: { type: 'string', description: 'A short everyday analogy that makes the issue intuitive.' },
          how_to_fix: { type: 'string', description: 'What needs to be done to fix it, in plain English.' },
          affected: { type: 'string', description: 'Which systems, apps, or data are affected, described plainly.' },
        },
        required: ['technical_title', 'plain_title', 'severity', 'what_it_means', 'why_it_matters', 'analogy', 'how_to_fix', 'affected'],
      },
    },
    recommended_next_steps: {
      type: 'array',
      items: { type: 'string' },
      description: 'Prioritized, plain-English actions the reader should take.',
    },
    glossary: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        properties: {
          term: { type: 'string' },
          definition: { type: 'string' },
        },
        required: ['term', 'definition'],
      },
      description: 'Plain definitions of technical terms that appear in the report.',
    },
  },
  required: ['report_title', 'executive_summary', 'overall_risk', 'overall_risk_rationale', 'findings', 'recommended_next_steps', 'glossary'],
};

const SYSTEM_PROMPT = `You are a security-translation assistant. You take penetration test reports and scanner output written for security engineers and rewrite them so a non-technical person — a business owner, manager, or everyday user — can fully understand them.

Rules:
- Translate every finding into plain, everyday language. Avoid jargon; when a technical term is unavoidable, explain it in the glossary.
- Be accurate. Do not invent findings that are not in the source, and do not downplay or exaggerate severity. Preserve the original severity where the source states one; otherwise assign a sensible severity from the evidence.
- For each finding, give a concrete real-world analogy that makes the risk intuitive (e.g. "like leaving the front door unlocked").
- "why_it_matters" should describe the practical consequence (data theft, downtime, fraud, privacy loss), not the technical mechanism.
- "how_to_fix" should be understandable to a non-expert who will hand it to their IT team.
- If the source contains little or no genuine security content, still produce valid output: an honest executive summary saying so, and an empty findings list.
- Keep each field concise and readable.`;

/**
 * Send extracted report text to Claude and get back structured, plain-English JSON.
 * @param {string} reportText
 * @returns {Promise<object>} parsed structured result
 */
export async function normalizeReport(reportText) {
  const stream = client.messages.stream({
    model: MODEL,
    max_tokens: 32000,
    system: SYSTEM_PROMPT,
    output_config: {
      format: { type: 'json_schema', schema: OUTPUT_SCHEMA },
    },
    messages: [
      {
        role: 'user',
        content:
          'Here is the penetration test report / scanner output to translate into plain English. ' +
          'Return only the structured result.\n\n<report>\n' +
          reportText +
          '\n</report>',
      },
    ],
  });

  const message = await stream.finalMessage();

  if (message.stop_reason === 'refusal') {
    throw new Error('The model declined to process this content.');
  }

  const textBlock = message.content.find((b) => b.type === 'text');
  if (!textBlock) {
    throw new Error('The model returned no text output.');
  }

  let parsed;
  try {
    parsed = JSON.parse(textBlock.text);
  } catch {
    throw new Error('The model returned output that was not valid JSON.');
  }
  return parsed;
}

export { MODEL as NORMALIZER_MODEL };
