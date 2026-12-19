use std::collections::{HashMap, HashSet};

use rusqlite::{Connection, OptionalExtension, params};
use serde::Serialize;

use crate::carousel::{self, Inputs, RESCUE_DAYS, Reason};
use crate::db;
use crate::error::AppError;
use crate::recipes::{self, Expiring, RecipeDetail};

const RECENT_DAYS: i64 = 7;
const PLAN_DAYS: i64 = 7;

#[derive(Serialize)]
pub struct Card {
    #[serde(flatten)]
    pub recipe: RecipeDetail,
    pub reason: Reason,
    pub saves: Vec<Expiring>,
    pub planned_day: Option<String>,
}

#[derive(Serialize)]
pub struct Today {
    pub date: String,
    pub eaten: Option<RecipeDetail>,
}

pub fn today(conn: &Connection) -> Result<Today, AppError> {
    let date = db::today(conn)?;
    let eaten_id: Option<i64> = conn
        .query_row(
            "SELECT recipe_id FROM meals WHERE day = ?1 AND status = 'eaten' ORDER BY id DESC LIMIT 1",
            [&date],
            |row| row.get(0),
        )
        .optional()?;
    let eaten = eaten_id.map(|id| recipes::detail(conn, id)).transpose()?;
    Ok(Today { date, eaten })
}

fn recipe_ids(conn: &Connection, sql: &str, day: &str) -> Result<HashSet<i64>, AppError> {
    let mut stmt = conn.prepare(sql)?;
    let ids = stmt.query_map([day], |row| row.get(0))?.collect::<Result<_, _>>()?;
    Ok(ids)
}

fn planned(conn: &Connection, day: &str) -> Result<HashMap<i64, String>, AppError> {
    let mut stmt = conn.prepare(&format!(
        "SELECT recipe_id, MIN(day) FROM meals
         WHERE status = 'planned' AND day >= ?1 AND day < date(?1, '+{PLAN_DAYS} days')
         GROUP BY recipe_id"
    ))?;
    let rows = stmt.query_map([day], |row| Ok((row.get(0)?, row.get(1)?)))?.collect::<Result<_, _>>()?;
    Ok(rows)
}

pub fn carousel(conn: &Connection) -> Result<Vec<Card>, AppError> {
    let today = db::today(conn)?;
    let inputs = Inputs {
        today: &today,
        recipes: recipes::summaries(conn)?,
        expiring: recipes::expiring_by_recipe(conn, RESCUE_DAYS)?,
        planned: planned(conn, &today)?,
        hidden_today: recipe_ids(conn, "SELECT recipe_id FROM meals WHERE day = ?1 AND status IN ('skipped', 'eaten')", &today)?,
        eaten_recently: recipe_ids(
            conn,
            &format!("SELECT recipe_id FROM meals WHERE status = 'eaten' AND day >= date(?1, '-{RECENT_DAYS} days')"),
            &today,
        )?,
    };
    carousel::build(inputs)
        .into_iter()
        .map(|ranked| {
            Ok(Card {
                recipe: recipes::detail(conn, ranked.recipe.id)?,
                reason: ranked.reason,
                saves: ranked.saves,
                planned_day: ranked.planned_day,
            })
        })
        .collect()
}

fn ensure_recipe(conn: &Connection, recipe_id: i64) -> Result<(), AppError> {
    conn.query_row("SELECT 1 FROM recipes WHERE id = ?1", [recipe_id], |_| Ok(()))
        .optional()?
        .ok_or(AppError::NotFound("no such recipe"))
}

pub fn eaten(conn: &mut Connection, recipe_id: i64) -> Result<(), AppError> {
    ensure_recipe(conn, recipe_id)?;
    let tx = conn.transaction()?;
    let day = db::today(&tx)?;
    tx.execute(
        "UPDATE meals SET status = 'skipped', updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
         WHERE day = ?1 AND status = 'planned' AND recipe_id != ?2",
        params![day, recipe_id],
    )?;
    let updated = tx.execute(
        "UPDATE meals SET status = 'eaten', updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
         WHERE day = ?1 AND status = 'planned' AND recipe_id = ?2",
        params![day, recipe_id],
    )?;
    if updated == 0 {
        tx.execute(
            "INSERT INTO meals (day, recipe_id, status, source) VALUES (?1, ?2, 'eaten', 'suggested')",
            params![day, recipe_id],
        )?;
    }
    tx.commit()?;
    Ok(())
}

pub fn choose(conn: &mut Connection, recipe_id: i64) -> Result<(), AppError> {
    ensure_recipe(conn, recipe_id)?;
    let tx = conn.transaction()?;
    let day = db::today(&tx)?;
    tx.execute(
        "UPDATE meals SET status = 'skipped', updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
         WHERE day = ?1 AND status = 'planned'",
        [&day],
    )?;
    tx.execute(
        "INSERT INTO meals (day, recipe_id, status, source) VALUES (?1, ?2, 'planned', 'picked')",
        params![day, recipe_id],
    )?;
    tx.commit()?;
    Ok(())
}
