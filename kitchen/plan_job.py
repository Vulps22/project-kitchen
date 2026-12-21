from pathlib import Path

from .claude_job import fill, run, schema_object

PROMPT = Path(__file__).with_name("plan_prompt.md")
DATE = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}

MODE_RULES = {
    "full": "This is the Sunday plan: the whole week and the order. The order goes in on the first planned day and arrives that day.",
    "before_shopping": (
        "This is a last-minute change to this week's plan before the shopping is done: any recipe can be used, and the "
        "order is rebuilt from the plan. Keep days that still work as they are; change as few days as needed."
    ),
    "light": "This is a quick midweek re-plan using only what is in the house or already on the order (`coming_in_the_order`): every listed recipe can be cooked from those, and nothing new is bought. Keep days that still work as they are; change as few days as needed.",
}
TOP_UPS = (
    "`top_ups`: long-life base food worth topping up so there are always safe meals in the cupboard even if his appetite "
    "swings midweek (cheese, pasta, passata, herbs, spices and the like): items that are running low or missing and that "
    "several recipes use. Never short-life food: anything a planned recipe is missing is ordered for it automatically, so "
    "leave those out. Use ingredient ids from the recipes' `missing_now` or `in_the_house`. Keep it short; an empty list is fine."
)
ORDER_RULES = {
    "full": TOP_UPS,
    "before_shopping": TOP_UPS,
    "light": "`top_ups` must be empty: nothing is bought midweek.",
}

SCHEMA = schema_object(
    {
        "meals": {
            "type": "array",
            "items": schema_object({"day": DATE, "recipe_id": {"type": "integer"}, "why": {"type": "string"}}),
        },
        "top_ups": {
            "type": "array",
            "items": schema_object({"ingredient_id": {"type": "integer"}, "why": {"type": "string"}}),
        },
        "summary": {"type": "string"},
    }
)


async def plan(context, mode, folder, refused=None, on_progress=lambda line: None, timeout=600, shop=False):
    retry = (
        f"Your last answer was refused: {refused}. Answer again with that fixed." if refused else ""
    )
    rules = "before_shopping" if shop else mode
    prompt = fill(
        PROMPT,
        {"mode": mode, "mode_rules": MODE_RULES[rules], "order_rules": ORDER_RULES[rules], "retry": retry, "context": context},
    )
    answer, _ = await run(prompt, SCHEMA, folder, on_progress=on_progress, timeout=timeout, finishing="Writing up the plan")
    return answer
