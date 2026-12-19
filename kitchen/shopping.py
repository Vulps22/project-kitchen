def add_missing(conn, recipe_id):
    return conn.execute(
        """INSERT OR IGNORE INTO shopping_list (ingredient_id, recipe_id)
           SELECT ri.ingredient_id, ri.recipe_id
           FROM recipe_ingredients ri
           WHERE ri.recipe_id = ? AND ri.alternative_to IS NULL
             AND NOT EXISTS (
               SELECT 1 FROM recipe_ingredients opt JOIN on_hand h ON h.ingredient_id = opt.ingredient_id
               WHERE opt.recipe_id = ri.recipe_id
                 AND (opt.id = ri.id OR opt.alternative_to = ri.id))""",
        (recipe_id,),
    ).rowcount
