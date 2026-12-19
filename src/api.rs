use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::routing::{delete, get, post, put};
use axum::{Json, Router};
use serde::{Deserialize, Serialize};

use crate::db::Db;
use crate::error::AppError;
use crate::ingredients::{self, IngredientCard};
use crate::meals::{self, Card, Today};
use crate::recipes::{self, Opinion, RecipeDetail, RecipeSummary};
use crate::shopping;
use crate::stock;
use crate::warnings::{self, Warning};

#[derive(Deserialize)]
struct RecipeChoice {
    recipe_id: i64,
}

#[derive(Serialize)]
struct Added {
    added: usize,
}

#[derive(Deserialize)]
struct OpinionBody {
    opinion: Opinion,
}

pub fn router(db: Db) -> Router {
    Router::new()
        .route("/api/today", get(today))
        .route("/api/carousel", get(carousel))
        .route("/api/today/eaten", post(eaten))
        .route("/api/today/choose", post(choose))
        .route("/api/stock/{id}", delete(stock_remove))
        .route("/api/stock/{id}/opened", post(stock_opened))
        .route("/api/ingredients", get(ingredient_cards))
        .route("/api/shopping", post(shopping_add))
        .route("/api/warnings", get(warning_list))
        .route("/api/recipes", get(recipe_list))
        .route("/api/recipes/{id}", get(recipe_detail))
        .route("/api/recipes/{id}/opinion", put(recipe_opinion))
        .with_state(db)
}

async fn today(State(db): State<Db>) -> Result<Json<Today>, AppError> {
    db.with(|c| meals::today(c)).map(Json)
}

async fn carousel(State(db): State<Db>) -> Result<Json<Vec<Card>>, AppError> {
    db.with(|c| meals::carousel(c)).map(Json)
}

async fn eaten(State(db): State<Db>, Json(body): Json<RecipeChoice>) -> Result<Json<Today>, AppError> {
    db.with(|c| {
        meals::eaten(c, body.recipe_id)?;
        meals::today(c)
    })
    .map(Json)
}

async fn choose(State(db): State<Db>, Json(body): Json<RecipeChoice>) -> Result<Json<Today>, AppError> {
    db.with(|c| {
        meals::choose(c, body.recipe_id)?;
        meals::today(c)
    })
    .map(Json)
}

async fn stock_remove(State(db): State<Db>, Path(id): Path<i64>) -> Result<StatusCode, AppError> {
    db.with(|c| stock::remove(c, id)).map(|()| StatusCode::NO_CONTENT)
}

async fn warning_list(State(db): State<Db>) -> Result<Json<Vec<Warning>>, AppError> {
    db.with(|c| warnings::expired(c)).map(Json)
}

async fn recipe_list(State(db): State<Db>) -> Result<Json<Vec<RecipeSummary>>, AppError> {
    db.with(|c| recipes::summaries(c)).map(Json)
}

async fn recipe_detail(State(db): State<Db>, Path(id): Path<i64>) -> Result<Json<RecipeDetail>, AppError> {
    db.with(|c| recipes::detail(c, id)).map(Json)
}

async fn recipe_opinion(State(db): State<Db>, Path(id): Path<i64>, Json(body): Json<OpinionBody>) -> Result<StatusCode, AppError> {
    db.with(|c| recipes::set_opinion(c, id, body.opinion)).map(|()| StatusCode::NO_CONTENT)
}

async fn stock_opened(State(db): State<Db>, Path(id): Path<i64>) -> Result<StatusCode, AppError> {
    db.with(|c| stock::mark_opened(c, id)).map(|()| StatusCode::NO_CONTENT)
}

async fn ingredient_cards(State(db): State<Db>) -> Result<Json<Vec<IngredientCard>>, AppError> {
    db.with(|c| ingredients::cards(c)).map(Json)
}

async fn shopping_add(State(db): State<Db>, Json(body): Json<RecipeChoice>) -> Result<Json<Added>, AppError> {
    db.with(|c| shopping::add_missing(c, body.recipe_id)).map(|added| Json(Added { added }))
}
