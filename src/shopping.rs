use rusqlite::Connection;

use crate::error::AppError;

pub fn add_missing(conn: &mut Connection, recipe_id: i64) -> Result<usize, AppError> {
    let tx = conn.transaction()?;
    let added = tx.execute(
        "INSERT OR IGNORE INTO shopping_list (ingredient_id, recipe_id)
         SELECT ri.ingredient_id, ri.recipe_id
         FROM recipe_ingredients ri
         WHERE ri.recipe_id = ?1 AND ri.alternative_to IS NULL
           AND NOT EXISTS (
             SELECT 1 FROM recipe_ingredients opt JOIN stock_status s ON s.ingredient_id = opt.ingredient_id
             WHERE opt.recipe_id = ri.recipe_id
               AND (opt.ingredient_id = ri.ingredient_id OR opt.alternative_to = ri.ingredient_id)
               AND s.status != 'off')",
        [recipe_id],
    )?;
    tx.commit()?;
    Ok(added)
}
