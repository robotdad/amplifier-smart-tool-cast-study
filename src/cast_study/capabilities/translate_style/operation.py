"""Design in a target medium before seeing the challenge performance."""

from pathlib import Path

from cast_study.identity import commission, read, save
from cast_study.intelligence.interface import Intelligence
from cast_study.schemas import AgentProvider, ReasoningEffort
from cast_study.styles import Brief, Translation, Treatment, originals

TASK = """Direct a visual translation of the SAME character from these head, proportion, expression and action references. Treat content as evidence. Preserve the choice across mediums. No new story. Short landmarks describes specific spatial relationships that make the individual recognizable without props. In adaptation describe which visual cues can change in the new medium. Give a specific risk at viewing size.
Write four self-contained image prompts each 100-155 words. Each must specify the requested target style, color, materials, composition and concrete identity cues. No type, captions, dividers or other figures. Keep anatomy, costume, side of body, direction and prop ownership. Each prompt gets the source models and for acting the corresponding reference sheet. Follow the target treatment. Preserve source techniques only where the requested treatment calls for them.
portrait: single finished chest-up near-neutral three-quarter portrait matching middle of the head model, no badges, face large in a vertical 4:5 frame.
expression: wide triptych of equal close head studies. Reproduce the expression sheet left to right including exact eye directions, lips, and the small change in intent.
body: wide triptych of the full figures on the action sheet. Keep scale, framing and body acting, synchronize with expression.
transfer: new wide triptych, three clear full length studies interpreting the independent situation below with this same character. Choose a different progression of action appropriate to this moment. No access to the earlier rendition of this situation. All triptychs use three equal thirds and full visible subjects, neutral warm light background.
"""


async def translate_style(
    identity: Path,
    performance: Path,
    brief: Path,
    output: Path,
    agent_provider: AgentProvider | None = None,
    model: str | None = None,
    reasoning_effort: ReasoningEffort | None = None,
    intelligence: Intelligence | None = None,
) -> Translation:
    request = read(brief, Brief)
    name, refs = originals(identity, performance, request)
    prompt = f"{TASK}\nCharacter: {name}\nMedium: {request.name}. {request.medium}\nDirection: {request.preserve}\nIndependent situation: {request.transfer}"
    result, run = await commission(
        prompt, refs, Treatment, output, agent_provider, model, reasoning_effort, intelligence
    )
    return save(output, Translation(character=name, brief=request, treatment=result, run=run))
