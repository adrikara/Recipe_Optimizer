PRAGMA foreign_keys = ON;

-- Daily Targets
INSERT INTO daily_goals (target_calories, min_protein_g, min_fiber_g, max_beef_tuna_per_week, allow_pork)
VALUES (1650, 110, 25, 2, 0);

-- Ingredients (Macros per 100g)
INSERT INTO ingredients (
    ingredient_id, name, category, substitution_group,
    calories_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, fiber_per_100g,
    contains_pork, is_beef_or_tuna
) VALUES
(1,  'Whole Wheat Flour',                      'Carb/Grain',    NULL,         340, 13.2, 72.0,  2.5, 10.7, 0, 0),
(2,  'Low-Fat Cottage Cheese',                 'Dairy',         NULL,          82, 11.1,  4.3,  2.3,  0.0, 0, 0),
(3,  'Whole Eggs',                             'Protein',       NULL,         143, 12.6,  0.7,  9.5,  0.0, 0, 0),
(4,  'Shredded Cheddar Cheese',                'Dairy',         NULL,         403, 22.9,  3.1, 33.3,  0.0, 0, 0),
(5,  'Kirkland Non-Fat Greek Yogurt',          'Dairy',         NULL,          59, 10.6,  3.5,  0.0,  0.0, 0, 0),
(6,  'Unsweetened Almond Milk',                'Dairy',         NULL,          13,  0.4,  0.4,  1.1,  0.2, 0, 0),
(7,  'Granulated Sugar',                       'Pantry/Sauce',  NULL,         387,  0.0,100.0,  0.0,  0.0, 0, 0),
(8,  'Milled Flaxseed & Chia Seed Blend',      'Pantry/Sauce',  NULL,         510, 18.0, 35.0, 36.0, 30.0, 0, 0),
(9,  'Fairlife Fat-Free Milk',                 'Dairy',         NULL,          33,  5.4,  2.5,  0.0,  0.0, 0, 0),
(10, 'Unflavored Collagen Powder',             'Protein',       NULL,         350, 90.0,  0.0,  0.0,  0.0, 0, 0),
(11, 'Honey',                                  'Pantry/Sauce',  NULL,         304,  0.3, 82.4,  0.0,  0.2, 0, 0),
(12, 'Fresh Baby Spinach',                     'Produce',       NULL,          23,  2.9,  3.6,  0.4,  2.2, 0, 0),
(13, 'Fresh Kale',                             'Produce',       NULL,          35,  2.9,  4.4,  1.5,  4.1, 0, 0),
(14, 'Fresh Ginger',                           'Produce',       NULL,          80,  1.8, 17.8,  0.8,  2.0, 0, 0),
(15, 'Frozen Mango Chunks',                    'Produce',       NULL,          60,  0.8, 15.0,  0.4,  1.6, 0, 0),
(16, 'Frozen Pineapple Chunks',                'Produce',       NULL,          50,  0.5, 13.1,  0.1,  1.4, 0, 0),
(17, 'Crepini Cottage Cheese Protein Pancakes','Protein',       NULL,         158, 14.4, 11.5,  5.8,  0.7, 0, 0),
(18, 'Kirkland Organic Hemp Hearts',           'Pantry/Sauce',  NULL,         567, 33.3,  6.7, 46.7,  3.3, 0, 0),
(19, 'Pomegranate Arils',                      'Produce',       NULL,          83,  1.7, 18.7,  1.2,  4.0, 0, 0),
(20, 'Protein Pasta (Dry)',                    'Carb/Grain',    'pasta',      339, 17.9, 67.9,  1.8,  7.1, 0, 0),
(21, 'Regular Pasta (Dry)',                    'Carb/Grain',    'pasta',      357, 12.5, 75.0,  1.8,  3.6, 0, 0),
(22, 'Unsalted Butter',                        'Dairy',         NULL,         717,  0.9,  0.1, 81.1,  0.0, 0, 0),
(23, 'Fresh Garlic',                           'Produce',       NULL,         149,  6.4, 33.1,  0.5,  2.1, 0, 0),
(24, 'Flat Rice Noodles (Dry)',                'Carb/Grain',    NULL,         364,  6.0, 80.2,  0.6,  1.6, 0, 0),
(25, 'Extra-Firm Tofu',                        'Protein',       NULL,         106, 11.8,  2.4,  5.9,  1.2, 0, 0),
(26, 'Liquid Egg Whites',                      'Protein',       NULL,          52, 10.9,  0.7,  0.2,  0.0, 0, 0),
(27, 'Broccoli Florets',                       'Produce',       NULL,          34,  2.8,  6.6,  0.4,  2.6, 0, 0),
(28, 'Avocado Oil',                            'Pantry/Sauce',  NULL,         884,  0.0,  0.0,100.0,  0.0, 0, 0),
(29, 'Low-Sodium Soy Sauce',                   'Pantry/Sauce',  NULL,          53,  8.1,  4.9,  0.6,  0.8, 0, 0),
(30, 'Chili Oil',                              'Pantry/Sauce',  NULL,         714,  0.0,  7.1, 71.4,  0.0, 0, 0),
(31, 'Sesame Oil',                             'Pantry/Sauce',  NULL,         884,  0.0,  0.0,100.0,  0.0, 0, 0),
(32, 'Cornstarch',                             'Pantry/Sauce',  NULL,         381,  0.3, 91.3,  0.1,  0.9, 0, 0),
(33, 'Dark Soy Sauce',                         'Pantry/Sauce',  NULL,          60,  6.0,  8.0,  0.0,  0.0, 0, 0),
(34, 'Mirin',                                  'Pantry/Sauce',  NULL,         226,  0.0, 43.0,  0.0,  0.0, 0, 0),
(35, 'White Basmati Rice (Dry)',               'Carb/Grain',    'white_rice', 356,  7.1, 77.8,  0.6,  1.3, 0, 0),
(36, 'White Jasmine Rice (Dry)',               'Carb/Grain',    'white_rice', 356,  6.7, 80.0,  0.5,  1.1, 0, 0),
(37, 'Beyond Beef',                            'Protein',       NULL,         204, 18.6,  6.2, 12.4,  1.8, 0, 0),
(38, 'Marinara Sauce',                         'Pantry/Sauce',  NULL,          56,  1.6,  8.0,  1.6,  1.6, 0, 0),
(39, 'Shredded Mozzarella Cheese',             'Dairy',         NULL,         286, 25.0,  3.6, 17.9,  0.0, 0, 0),
(40, 'Turkey Pepperoni',                       'Protein',       NULL,         233, 30.0,  0.0, 13.3,  0.0, 0, 0),
(41, 'Romaine Lettuce',                        'Produce',       NULL,          17,  1.2,  3.3,  0.3,  2.1, 0, 0),
(42, 'Cucumber',                               'Produce',       NULL,          15,  0.7,  3.6,  0.1,  0.5, 0, 0),
(43, 'Gourmet Cherry Tomatoes',                'Produce',       NULL,          18,  0.9,  3.9,  0.2,  1.2, 0, 0),
(44, 'Carrots',                                'Produce',       NULL,          41,  0.9,  9.6,  0.2,  2.8, 0, 0),
(45, 'Celery',                                 'Produce',       NULL,          14,  0.7,  3.0,  0.2,  1.6, 0, 0),
(46, 'Fresh Lime Juice',                       'Produce',       NULL,          25,  0.4,  8.4,  0.1,  0.4, 0, 0),
(47, 'Red Onion',                              'Produce',       NULL,          40,  1.1,  9.3,  0.1,  1.7, 0, 0),
(48, 'Pickled Spanish Olives',                 'Pantry/Sauce',  NULL,         145,  1.0,  3.8, 15.3,  3.3, 0, 0),
(49, 'Wegmans Hot Banana Peppers',             'Pantry/Sauce',  NULL,          33,  0.0,  6.7,  0.0,  3.3, 0, 0),
(50, 'Kirkland 11/15 Raw Jumbo Shrimp',        'Protein',       NULL,          85, 20.1,  0.0,  0.5,  0.0, 0, 0),
(51, 'Hot & Spicy Momofuku Noodles',           'Carb/Grain',    NULL,         337, 10.5, 61.1,  5.3,  3.2, 0, 0),
(52, 'Beef Bone Broth',                        'Pantry/Sauce',  NULL,          17,  3.8,  0.0,  0.0,  0.0, 0, 0),
(53, 'Corn Kernels',                           'Produce',       NULL,          86,  3.3, 19.0,  1.4,  2.0, 0, 0),
(54, 'Black Fungus (Hydrated)',                'Produce',       NULL,          25,  0.5,  6.8,  0.1,  3.3, 0, 0),
(55, 'Buldak Hot Sauce',                       'Pantry/Sauce',  NULL,         200,  0.0, 40.0,  0.0,  0.0, 0, 0),
(56, 'Kirkland Farmed Atlantic Salmon',        'Protein',       NULL,         168, 19.9,  0.0,  9.2,  0.0, 0, 0),
(57, 'Bistro Style Potato Wedges',             'Carb/Grain',    NULL,         143,  2.4, 23.8,  4.2,  2.4, 0, 0),
(58, 'Lean Ground Beef (90/10)',               'Protein',       NULL,         176, 20.0,  0.0, 10.0,  0.0, 0, 1),
(59, 'Dry Red Lentils',                        'Protein',       NULL,         358, 23.9, 63.1,  2.2, 10.8, 0, 0),
(60, 'Red Apple',                              'Produce',       NULL,          52,  0.3, 13.8,  0.2,  2.4, 0, 0),
(61, 'Medjool Date',                           'Produce',       NULL,         277,  1.8, 75.0,  0.2,  6.7, 0, 0),
(62, 'Dried Jujube Berries',                   'Pantry/Sauce',  NULL,         287,  3.7, 73.6,  1.1,  6.0, 0, 0),
(63, 'Dried Goji Berries',                     'Pantry/Sauce',  NULL,         349, 14.3, 77.1,  0.4, 13.0, 0, 0),
(64, 'SkinnyPop Organic Popcorn',              'Snack',         NULL,         536,  7.1, 53.6, 35.7, 10.7, 0, 0),
(65, 'Sunny Fruit Organic Dried Figs',         'Snack',         NULL,         275,  3.8, 65.0,  0.0, 10.0, 0, 0),
(66, 'Kirkland Soft & Chewy Granola Bar',      'Snack',         NULL,         417,  4.2, 70.8, 12.5,  4.2, 0, 0),
(67, 'Low-Fat Mozzarella Cheese Stick',        'Snack',         NULL,         214, 28.6,  0.0,  8.9,  0.0, 0, 0),
(68, 'Perrys Ice Cream',                       'Snack',         NULL,         232,  4.2, 27.4, 11.6,  0.0, 0, 0),
(69, 'Dill Pickles',                           'Snack',         NULL,          14,  0.5,  2.4,  0.2,  1.0, 0, 0),
(70, 'Dry-Roasted Edamame',                    'Snack',         NULL,         433, 46.7, 30.0, 16.7, 16.7, 0, 0),
(71, 'Spiced Roasted Chickpeas',               'Snack',         NULL,         429, 21.4, 53.6, 14.3, 17.9, 0, 0);

-- Initial Seed Pantry Stock (fully stocked starter values for testing the solver)
INSERT INTO pantry_inventory (ingredient_id, grams_on_hand, low_stock_threshold_g)
SELECT ingredient_id, 1000.0, 100.0 FROM ingredients;

-- Recipes (All 28)
INSERT INTO recipes (recipe_id, name, meal_type, prep_time_mins, servings, notes) VALUES
(1,  'Double-Egg Cheddar & Whole Wheat Protein Biscuits', 'Breakfast',    25,  6, 'Baked whole-wheat cottage cheese biscuits'),
(2,  'Greek Yogurt Protein Waffles',                      'Breakfast',    20, 10, 'Cuisinart waffle maker batch'),
(3,  'Sweet & Smooth Detox Island Green',                 'Breakfast',     5,  1, '18 oz smoothie with collagen'),
(4,  'Crepini Cottage Cheese Protein Pancakes',           'Breakfast',     5,  1, '1 pack of 4 pancakes'),
(5,  'Greek Yogurt Bowl with Hemp Hearts & Pomegranate',  'Breakfast',     5,  1, 'With honey, lemon, and lime'),
(6,  'Garlic Butter Pasta',                               'Lunch/Dinner', 15,  2, 'Uses protein pasta; interchangeable with regular pasta'),
(7,  'Spicy Tofu & Broccoli Stir-Fry',                    'Lunch/Dinner', 20,  2, 'Stovetop stir-fry with chili oil sauce'),
(8,  'Crispy Baked Spicy Tofu & White Rice',              'Lunch/Dinner', 35,  4, 'Works with white basmati or white jasmine rice'),
(9,  'Spicy Beyond Beef Patty',                           'Lunch/Dinner', 10,  4, 'Seasoned smashed patty only'),
(10, 'Cottage Cheese Pizza with Turkey Pepperoni',        'Lunch/Dinner', 20,  2, '2-ingredient dough topped with sauce, mozzarella, turkey pepperoni'),
(11, 'Tangy Banana Pepper & Lime Salad',                  'Lunch/Dinner', 20,  4, 'Meal-prep salad with banana pepper brine dressing'),
(12, 'Spicy Shrimp & Black Fungus Ramen',                 'Lunch/Dinner', 15,  1, 'Leftover broth not consumed (absorption_factor = 0.25)'),
(13, 'Seasoned Atlantic Salmon & Bistro Potato Wedges',   'Lunch/Dinner', 20,  1, '1 frozen salmon fillet + 1 serving potato wedges'),
(14, 'Spicy Ground Beef Protein Lentil Pasta',            'Lunch/Dinner', 35,  4, 'Counts toward max 2x/week beef/tuna limit'),
(15, 'Chinese Fruit & Herbal Tea',                        'Snack',        35,  1, 'Brewed in cast iron teapot'),
(16, 'Citrus Salted Pomegranate',                         'Snack',         2,  1, 'Pomegranate with lemon, lime, and salt'),
(17, 'Gourmet Tomato Medley',                             'Snack',         1,  1, '1 cup hothouse tomatoes'),
(18, 'SkinnyPop Organic Popcorn',                         'Snack',         1,  1, '1 serving (28g)'),
(19, 'Sunny Fruit Organic Dried Figs',                    'Snack',         1,  1, '2-3 dried figs (40g)'),
(20, 'Kirkland Soft & Chewy Granola Bar',                 'Snack',         1,  1, '1 bar (24g)'),
(21, 'Wegmans Hot Banana Peppers',                        'Snack',         1,  1, '1/4 cup (30g)'),
(22, 'Low-Fat Cheese Stick',                              'Snack',         1,  1, '1 mozzarella stick (28g)'),
(23, 'Perrys Ice Cream',                                  'Snack',         1,  1, '2/3 cup (95g)'),
(24, 'Dill Pickles',                                      'Snack',         1,  1, '1-2 spears (50g)'),
(25, 'Turkey Pepperoni & Cheese Stick Plate',             'Snack',         2,  1, 'High-protein savory snack plate'),
(26, 'Dry-Roasted Edamame',                               'Snack',         1,  1, '1 snack pack (30g)'),
(27, 'Spiced Roasted Chickpeas',                          'Snack',         1,  1, '1/4 cup (28g)'),
(28, 'Peeled Carrots with Sea Salt & ACV',                'Snack',         5,  1, '2 medium carrots with sea salt and apple cider vinegar');

-- Recipe Ingredients (Full Batch Grams)
INSERT INTO recipe_ingredients (recipe_id, ingredient_id, grams_required, absorption_factor) VALUES
-- 1. Double-Egg Cheddar & Whole Wheat Protein Biscuits (6 servings)
(1,  1, 180, 1.0), (1,  2, 226, 1.0), (1,  3, 100, 1.0), (1,  4,  56, 1.0),

-- 2. Greek Yogurt Protein Waffles (10 servings)
(2,  5, 340, 1.0), (2,  3, 100, 1.0), (2,  6, 240, 1.0), (2,  7,  25, 1.0), (2,  1, 240, 1.0), (2,  8,  27, 1.0),

-- 3. Sweet & Smooth Detox Island Green (1 serving)
(3,  9, 120, 1.0), (3, 10,  20, 1.0), (3,  8,   9, 1.0), (3, 11,  10, 1.0), (3, 12,  15, 1.0),
(3, 13,   8, 1.0), (3, 14,   2, 1.0), (3, 15, 124, 1.0), (3, 16,  55, 1.0),

-- 4. Crepini Cottage Cheese Protein Pancakes (1 serving)
(4, 17, 139, 1.0),

-- 5. Greek Yogurt Bowl with Hemp Hearts & Pomegranate (1 serving)
(5,  5, 170, 1.0), (5, 18,  30, 1.0), (5, 19,  87, 1.0), (5, 11,  15, 1.0),

-- 6. Garlic Butter Pasta (2 servings, Protein Pasta default)
(6, 20, 113, 1.0), (6, 22,  28, 1.0), (6, 23,  12, 1.0),

-- 7. Spicy Tofu & Broccoli Stir-Fry (2 servings)
(7, 24, 142, 1.0), (7, 25, 198, 1.0), (7, 26, 100, 1.0), (7, 27, 180, 1.0), (7, 28,  14, 1.0),
(7, 29,  30, 1.0), (7, 30,  14, 1.0), (7, 31,   5, 1.0), (7, 23,   6, 1.0),

-- 8. Crispy Baked Spicy Tofu & White Rice (4 servings, Basmati default; Jasmine in same substitution_group)
(8, 25, 794, 1.0), (8, 32,  28, 1.0), (8, 29,  30, 1.0), (8, 33,  30, 1.0),
(8, 34,  30, 1.0), (8, 28,  28, 1.0), (8, 23,  12, 1.0), (8, 35, 185, 1.0),

-- 9. Spicy Beyond Beef Patty (4 servings)
(9, 37, 454, 1.0),

-- 10. Cottage Cheese Pizza with Turkey Pepperoni (2 servings)
(10,  2, 226, 1.0), (10,  1, 120, 1.0), (10, 38, 125, 1.0), (10, 39,  56, 1.0), (10, 40,  15, 1.0),

-- 11. Tangy Banana Pepper & Lime Salad (4 servings)
(11, 41, 400, 1.0), (11, 42, 300, 1.0), (11, 43, 150, 1.0), (11, 44, 122, 1.0), (11, 45, 120, 1.0),
(11, 46,  61, 1.0), (11, 47,  55, 1.0), (11, 48,  45, 1.0), (11, 49,  30, 1.0), (11, 28,  14, 1.0),

-- 12. Spicy Shrimp & Black Fungus Ramen (1 serving)
(12, 50, 175, 1.0), (12, 51,  95, 1.0), (12, 52, 120, 0.25), (12, 53,  50, 1.0),
(12, 54,  15, 1.0), (12, 29,  12.5, 1.0), (12, 55, 3.5, 1.0), (12, 23,   2, 1.0),

-- 13. Seasoned Atlantic Salmon & Bistro Potato Wedges (1 serving)
(13, 56, 196, 1.0), (13, 57,  84, 1.0),

-- 14. Spicy Ground Beef Protein Lentil Pasta (4 servings)
(14, 58, 113, 1.0), (14, 59,  96, 1.0), (14, 38, 680, 1.0), (14, 20, 227, 1.0), (14, 30,  14, 1.0),

-- 15. Chinese Fruit & Herbal Tea (1 serving)
(15, 60,  90, 1.0), (15, 61,  24, 1.0), (15, 62,  18, 1.0), (15, 63,   9, 1.0), (15, 14,  12, 1.0),

-- 16. Citrus Salted Pomegranate
(16, 19, 174, 1.0),

-- 17. Gourmet Tomato Medley
(17, 43, 150, 1.0),

-- 18. SkinnyPop Organic Popcorn
(18, 64,  28, 1.0),

-- 19. Sunny Fruit Organic Dried Figs
(19, 65,  40, 1.0),

-- 20. Kirkland Soft & Chewy Granola Bar
(20, 66,  24, 1.0),

-- 21. Wegmans Hot Banana Peppers
(21, 49,  30, 1.0),

-- 22. Low-Fat Cheese Stick
(22, 67,  28, 1.0),

-- 23. Perrys Ice Cream
(23, 68,  95, 1.0),

-- 24. Dill Pickles
(24, 69,  50, 1.0),

-- 25. Turkey Pepperoni & Cheese Stick Plate
(25, 67,  28, 1.0), (25, 40,  15, 1.0), (25, 69,  50, 1.0),

-- 26. Dry-Roasted Edamame
(26, 70,  30, 1.0),

-- 27. Spiced Roasted Chickpeas
(27, 71,  28, 1.0),

-- 28. Peeled Carrots with Sea Salt & ACV
(28, 44, 122, 1.0);