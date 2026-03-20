import asyncio
from app.services.llm import generate_explanation_with_llm, llm_provider, llm_enabled

async def main():
    print('provider', llm_provider(), 'enabled', llm_enabled())
    out = await generate_explanation_with_llm(
        scenario_category='leadership',
        scenario_text='A teammate missed a deadline and tension is high.',
        option_text='Hold a private coaching conversation and align next steps.',
        free_text='I want to handle this calmly and clearly.',
        retrieved_knowledge=[{'framework':'CBT','text':'Focus on behaviors and specific next actions.'}],
    )
    print('none' if out is None else out[:300])

asyncio.run(main())
