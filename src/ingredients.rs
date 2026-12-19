use std::collections::HashMap;

use rusqlite::Connection;
use serde::Serialize;

use crate::error::AppError;
use crate::stock::{self, StockItem};

#[derive(Serialize)]
pub struct RecipeRef {
    pub id: i64,
    pub name: String,
    pub needed: i64,
    pub have: i64,
    pub missing: Option<String>,
}

#[derive(Serialize)]
pub struct IngredientCard {
    pub id: Option<i64>,
    pub name: String,
    pub packs: Vec<StockItem>,
    pub recipes: Vec<RecipeRef>,
}

fn names(conn: &Connection) -> Result<HashMap<i64, String>, AppError> {
    let mut stmt = conn.prepare("SELECT id, name FROM ingredients")?;
    let rows = stmt.query_map([], |row| Ok((row.get(0)?, row.get(1)?)))?.collect::<Result<_, _>>()?;
    Ok(rows)
}

fn recipes_by_ingredient(conn: &Connection) -> Result<HashMap<i64, Vec<RecipeRef>>, AppError> {
    let mut stmt = conn.prepare(
        "SELECT DISTINCT ri.ingredient_id, w.recipe_id, w.recipe, w.needed, w.have, w.missing
         FROM recipe_ingredients ri JOIN what_can_i_cook w ON w.recipe_id = ri.recipe_id
         ORDER BY w.needed - w.have, w.recipe",
    )?;
    let mut map: HashMap<i64, Vec<RecipeRef>> = HashMap::new();
    let rows = stmt.query_map([], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            RecipeRef { id: row.get(1)?, name: row.get(2)?, needed: row.get(3)?, have: row.get(4)?, missing: row.get(5)? },
        ))
    })?;
    for row in rows {
        let (ingredient_id, recipe) = row?;
        map.entry(ingredient_id).or_default().push(recipe);
    }
    Ok(map)
}

pub fn capitalised(name: &str) -> String {
    let mut chars = name.chars();
    chars.next().map(|c| c.to_uppercase().chain(chars).collect()).unwrap_or_default()
}

pub fn cards(conn: &Connection) -> Result<Vec<IngredientCard>, AppError> {
    let names = names(conn)?;
    let mut recipes = recipes_by_ingredient(conn)?;
    let mut by_ingredient: HashMap<i64, Vec<StockItem>> = HashMap::new();
    let mut cards = Vec::new();

    for item in stock::list(conn)? {
        match item.ingredient_id {
            Some(id) => by_ingredient.entry(id).or_default().push(item),
            None => cards.push(IngredientCard { id: None, name: item.item.clone(), packs: vec![item], recipes: Vec::new() }),
        }
    }
    for (id, packs) in by_ingredient {
        let name = names.get(&id).map(|n| capitalised(n)).unwrap_or_else(|| packs[0].item.clone());
        cards.push(IngredientCard { id: Some(id), name, packs, recipes: recipes.remove(&id).unwrap_or_default() });
    }
    cards.sort_by_key(|card| card.name.to_lowercase());
    Ok(cards)
}
