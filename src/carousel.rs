use std::collections::{HashMap, HashSet};

use serde::Serialize;

use crate::recipes::{Expiring, Opinion, RecipeSummary};

pub const MAX_CARDS: usize = 10;
pub const RESCUE_DAYS: i64 = 2;

#[derive(Serialize, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub enum Reason {
    Rescue,
    Tonight,
    ThisWeek,
    Liked,
    LikedMostly,
    Ready,
    Mostly,
}

pub struct Ranked {
    pub recipe: RecipeSummary,
    pub reason: Reason,
    pub saves: Vec<Expiring>,
    pub planned_day: Option<String>,
}

pub struct Inputs<'a> {
    pub today: &'a str,
    pub recipes: Vec<RecipeSummary>,
    pub expiring: HashMap<i64, Vec<Expiring>>,
    pub planned: HashMap<i64, String>,
    pub hidden_today: HashSet<i64>,
    pub eaten_recently: HashSet<i64>,
}

fn reason(recipe: &RecipeSummary, saves: bool, planned_day: Option<&str>, today: &str) -> Option<Reason> {
    let missing = recipe.needed - recipe.have;
    let liked = recipe.opinion == Opinion::Liked;
    match (saves && missing <= 1, planned_day, liked, missing) {
        (_, None, _, _) if recipe.opinion == Opinion::Disliked => None,
        (true, _, _, _) => Some(Reason::Rescue),
        (_, Some(day), _, _) if day == today => Some(Reason::Tonight),
        (_, Some(_), _, _) => Some(Reason::ThisWeek),
        (_, None, true, 0) => Some(Reason::Liked),
        (_, None, true, 1) => Some(Reason::LikedMostly),
        (_, None, false, 0) => Some(Reason::Ready),
        (_, None, false, 1) => Some(Reason::Mostly),
        _ => None,
    }
}

fn sort(cards: &mut [Ranked], eaten_recently: &HashSet<i64>) {
    cards.sort_by_cached_key(|card| {
        let planned = matches!(card.reason, Reason::Tonight | Reason::ThisWeek);
        let urgency = match card.reason {
            Reason::Rescue => card.saves.first().map(|e| e.days_left),
            Reason::Tonight | Reason::ThisWeek => None,
            _ => card.recipe.soonest_days_left,
        };
        (
            card.reason,
            !planned && eaten_recently.contains(&card.recipe.id),
            urgency.unwrap_or(i64::MAX),
            card.planned_day.is_none(),
            card.planned_day.clone(),
            card.recipe.needed - card.recipe.have,
            card.recipe.opinion != Opinion::Liked,
            card.recipe.name.clone(),
        )
    });
}

fn one_rescue_per_item(cards: &mut [Ranked], today: &str) {
    let mut covered: HashSet<String> = HashSet::new();
    for card in cards.iter_mut().filter(|c| c.reason == Reason::Rescue) {
        if card.saves.iter().all(|e| covered.contains(&e.item)) {
            if let Some(fallback) = reason(&card.recipe, false, card.planned_day.as_deref(), today) {
                card.reason = fallback;
            }
        }
        covered.extend(card.saves.iter().map(|e| e.item.clone()));
    }
}

pub fn build(mut inputs: Inputs) -> Vec<Ranked> {
    let mut cards: Vec<Ranked> = inputs
        .recipes
        .drain(..)
        .filter(|r| !inputs.hidden_today.contains(&r.id))
        .filter_map(|recipe| {
            let saves = inputs.expiring.remove(&recipe.id).unwrap_or_default();
            let planned_day = inputs.planned.remove(&recipe.id);
            let reason = reason(&recipe, !saves.is_empty(), planned_day.as_deref(), inputs.today)?;
            Some(Ranked { recipe, reason, saves, planned_day })
        })
        .collect();

    sort(&mut cards, &inputs.eaten_recently);
    one_rescue_per_item(&mut cards, inputs.today);
    sort(&mut cards, &inputs.eaten_recently);
    cards.truncate(MAX_CARDS);
    cards
}
