"""The table behind the fix: density (kg/m3) of the collision geoms per category, and what each value rests on. A number holds for every registry of the
category; a dict gives a value per registry (a registry that is missing keeps the default 100). Categories absent here keep 100 (see KEEP).
Basis: U = unit weight and size in USDA SR Legacy (food_portion.csv); F = FAO/INFOODS Density Database 2.0; I = listed package weight of an IKEA item of
that size (runs/sources/ikea.json); S1 = the case's mug source; E = estimate (material or filling known, no listed mass found)."""
W = "whole fruit or vegetable: about the density of water, "
D = {
 # fruit and vegetables
 "apple": (850, "U: 3 in. apple 182 g without core"), "avocado": (1000, "U: 201 g edible of one fruit"), "banana": (950, "U: medium, 118 g edible"),
 "bell_pepper": (600, "U: medium 2.75 x 2.5 in., 119 g (hollow)"), "broccoli": (500, "U: stalk 151 g (branched)"), "carrot": (1000, "U: medium 61 g"),
 "corn": (900, "F: maize ear 0.9"), "cucumber": (950, "U: 8.25 in., 301 g"), "eggplant": (700, "E: spongy flesh"), "garlic": (900, "E: " + W + "gaps between cloves"),
 "kiwi": (1000, "U: 2 in., 69 g"), "lemon": (950, "U: 2 3/8 in., 84 g without peel"), "lime": (950, "U: 2 in., 67 g"), "mango": (1000, "U: 336 g edible"),
 "mushroom": (600, "E: spongy; U: large 23 g"), "onion": (950, "U: 2.5 in., 110 g"), "orange": (950, "U: 2 5/8 in., 131 g edible"), "peach": (1000, "U: 2 2/3 in., 150 g edible"),
 "pear": (1000, "U: medium 178 g"), "potato": (1050, "U: medium 213 g"), "squash": (950, "U: zucchini, medium 196 g"), "sweet_potato": (1000, "U: 5 in., 130 g"),
 "tangerine": (900, "U: 2.5 in., 88 g edible"), "tomato": (1000, "U: 2.6 in., 123 g"), "lettuce": (450, "U: small head 324 g (loose leaves)"),
 "lemon_wedge": (950, "as lemon"), "tomato_slice": (1000, "as tomato; U: slice 20-27 g"), "pickle_slice": (1000, "E: " + W + "brined"),
 # meat, fish, dairy, egg
 "fish": (1000, "E: meat and fish are mostly water"), "steak": (1050, "E: lean meat"), "shrimp": (1000, "E: mostly water"), "chicken_drumstick": (1000, "E: meat and bone"),
 "turkey_slice": (1000, "E: lean meat"), "egg": (1050, "U: large 50 g without shell"), "cheese": (1100, "E: hard cheese"), "yogurt": (1050, "F: 1.03-1.08"), "milk": (1000, "F: 1.03, carton not full"),
 "cream_cheese_stick": (1000, "E: cream 0.94-1.0 (F)"),
 # bread, pastry, sweets, cooked food
 "bagel": (600, "U: 4.5 in., 131 g"), "baguette": (300, "F: bread 0.29"), "bread": (300, "F: bread 0.29"), "bread_flat": (300, "U: 4 in. pita 28 g"), "hotdog_bun": (200, "F: soft roll 0.18; U: 44 g"),
 "croissant": (350, "U: large 67 g"), "donut": (350, "U: 5 in., 122 g"), "cake": (400, "F: 0.415"), "cupcake": (400, "F: cake 0.415; U: 2.75 in. muffin 66 g"), "waffle": (300, "U: 4 in., 35 g"),
 "pancake": (450, "U: 38 g each"), "pizza": (600, "E: bread with cheese and sauce"), "hot_dog": (450, "U: roll 44 g; sausage E"), "kebab_skewer": (900, "E: meat and vegetables"),
 "chocolate": (1250, "E: solid chocolate"), "marshmallow": (200, "U: regular 7.2 g"), "sugar_cube": (900, "E: pressed sugar"), "cookie_dough_ball": (1100, "E: dense dough"),
 "ice_cube": (900, "ice 917"),
 # packaged food and drink (sold full)
 "beer": (1200, "F: beer 1.0; glass bottle E"), "wine": (1250, "F: wine 0.99; glass bottle E"), "liquor": (1200, "E: spirit in a glass bottle"), "bottled_drink": (1000, "F: soft drinks 1.02-1.03"),
 "bottled_water": (1000, "water"), "boxed_drink": (1000, "F: juice 1.04"), "can": (1000, "F: soft drinks 1.02-1.03"), "juice": (1000, "F: juice 1.04"), "coffee_cup": (1000, "F: coffee 1.0 (closed cup, a drink)"),
 "water_bottle": (1000, "water (closed bottle, a drink)"), "canned_food": (1000, "E: food in liquid"), "jam": (1300, "E: sugar-rich, glass jar"), "honey_bottle": (1400, "E: honey about 1400"),
 "syrup_bottle": (1300, "E: syrup about 1300"), "ketchup": (1100, "E: sauce"), "condiment_bottle": (1000, "E: sauce"), "mayonnaise": (950, "F: 0.91-1.0"), "mustard": (1000, "E: sauce"),
 "oil_and_vinegar_bottle": (1000, "I: glass bottle 19 cm 0.38 kg, half full of oil (F: 0.92)"), "paprika": (550, "F: spices 0.48-0.58"), "turmeric": (550, "F: spices 0.48-0.58"), "cinnamon": (550, "F: cinnamon 0.56"),
 "shaker": (1000, "E: full of salt"), "salt_and_pepper_shaker": (1000, "I: 0.075-0.15 kg each"), "flour_bag": (600, "F: wheat flour 0.48-0.67"), "cereal": (150, "F: flakes 0.10-0.18"),
 "boxed_food": (500, "E: dry food, box part full"), "bagged_food": (400, "E: dry food in a soft bag"), "bar": (600, "E: chocolate or granola bar in a loose wrapper"),
 # cleaning, decoration
 "bar_soap": (1000, "E: soap floats or just sinks"), "soap_dispenser": (1000, "soap solution; I: empty 0.21-0.58 kg"), "spray": (1000, "water-based cleaner, full"), "candle": (900, "I: pillar 10 cm 0.27 kg; wax"),
 "dish_brush": (600, "I: 0.06-0.08 kg"),
 # tableware
 "mug": ({"objaverse": 1500, "aigen": 1000}, "I: 25 cl 0.26, 37 cl 0.32, 36 cl 0.37 kg; S1: 0.357 kg"), "bowl": ({"objaverse": 500, "aigen": 200}, "I: 22-23 cm 0.50-0.67 kg"), "plate": ({"objaverse": 2200, "aigen": 1000}, "I: 25 cm 0.36-0.68, 26 cm 0.68-0.72 kg"),
 "glass_cup": (1000, "I: 27 cl 0.28, 45 cl 0.18 kg"), "jug": (1200, "I: 1.5 l 0.94, 1.7 l 0.96 kg"), "jug_wide_opening": (1200, "as jug"), "pitcher": (450, "I: 1.7 l 0.96 kg"),
 "teapot": (1200, "I: 0.6 l 0.30, 1.2 l 1.13 kg"), "tray": (600, "I: 37 x 29 cm 0.30, 52 x 35 cm 0.49 kg"), "placemat": (300, "I: 35 x 45 cm 0.06-0.13, 37 cm 0.20-0.30 kg"), "jar": (400, "I: 1.8-1.9 l 0.58-1.02 kg"),
 "fork": ({"objaverse": 4000, "aigen": 1700}, "I: 6 forks 0.23 kg"), "spoon": ({"objaverse": 3000, "aigen": 2000}, "E: steel, as fork"), "knife": (3000, "E: steel blade, wood or plastic handle"),
 # cookware and tools
 "pan": ({"objaverse": 1900, "aigen": 550}, "I: 24 cm 0.42, 28 cm 0.98-1.05 kg"), "pot": ({"lightwheel": 700, "aigen": 450}, "I: 3 l 0.96, 5 l 1.23-2.20 kg"), "saucepan": ({"objaverse": 1500, "lightwheel": 450}, "I: 1 l 0.53-0.96, 2 l 0.67-1.23 kg"),
 "saucepan_with_lid": (450, "as saucepan"), "saucepan_lid": (900, "I: 29 cm 0.70 kg"), "kettle_non_electric": (700, "E: steel kettle about 1 kg"), "oven_tray": (300, "I: 34 x 24 cm 0.62 kg"),
 "colander": (350, "I: 0.39-0.62 kg"), "strainer": (350, "I: 20 cm 0.16, 8 cm 0.22 kg"), "cheese_grater": ({"lightwheel": 450, "aigen": 170}, "I: 0.18-0.22 kg"), "cutting_board": (700, "I: bamboo 45 x 28 x 1.6 cm 1.40 kg; wood"),
 "rolling_pin": (700, "wood; I: 0.25 and 0.68 kg"), "wooden_spoon": (600, "wood; I: 0.02-0.06 kg"), "scissors": ({"objaverse": 3000, "aigen": 2000}, "E: steel blades, plastic handles"), "ladle": ({"objaverse": 3500, "aigen": 2000}, "I: 0.18-0.23 kg"),
 "spatula": (1500, "I: 0.10-0.12 kg"), "whisk": (600, "I: 0.09 kg"), "tongs": ({"lightwheel": 1000, "aigen": 2000}, "I: 0.14 kg"), "peeler": (600, "I: 0.03-0.04 kg"), "pizza_cutter": ({"lightwheel": 600, "aigen": 1700}, "I: 0.06-0.14 kg"),
 "reamer": (400, "E: plastic or glass"), "measuring_cup": (500, "E: plastic or steel"), "tupperware": (600, "I: 0.6-1.0 l 0.16-0.19 kg"), "digital_scale": (550, "I: 0.41 kg"),
 "blender_jug": (1000, "E: glass or thick plastic"), "aluminum_foil": (400, "E: 30 m roll in its box"),
 # only in the registry aigen
 "apricot": (1000, "U: 35 g"), "artichoke": (700, "U: medium 128 g (leaves)"), "asparagus": (900, "U: medium spear 16 g"), "beet": (1050, "U: 2 in., 82 g"), "brussel_sprout": (900, "U: 19 g"),
 "cabbage": (700, "U: 5.75 in. head 908 g"), "cantaloupe": (900, "U: 5 in., 552 g edible"), "cauliflower": (500, "U: 5-6 in. head 588 g"), "celery": (700, "U: medium stalk 40 g"), "cherry": (1000, "U: 8.2 g"),
 "chili_pepper": (600, "U: 45 g (hollow)"), "coconut": (900, "E: floats"), "dates": (1000, "U: 24 g"), "ginger": (1000, "E: root"), "grapes": (900, "U: 10 grapes 49 g; bunch"), "pickle": (1000, "E: brined"),
 "pineapple": (950, "U: 905 g edible"), "pomegranate": (950, "U: 4 in., 282 g"), "radish": (950, "U: large 9 g"), "raspberry": (700, "U: 1.9 g each (hollow)"), "strawberry": (900, "U: large 18 g"),
 "watermelon": (950, "E: floats"), "zucchini": (950, "U: medium 196 g"), "walnut": (600, "E: nut in its shell"),
 "bacon": (1000, "E: meat"), "chicken_breast": (1050, "E: lean meat"), "ham": (1050, "E: lean meat"), "lamb_chop": (1050, "E: meat"), "lobster": (1000, "E: about neutral in water"), "pork_chop": (1050, "E: meat"),
 "pork_loin": (1050, "E: meat"), "salami": (1050, "E: meat"), "sausage": (1000, "E: meat"), "scallops": (1000, "E: mostly water"), "skewers": (900, "as kebab_skewer"), "kebabs": (900, "as kebab_skewer"),
 "sushi": (1000, "E: rice and fish"), "tofu": (1050, "U: 0.5 cup 124-126 g"), "butter_stick": (900, "F: 0.911"), "burrito": (900, "U: 241 g"), "dumpling": (1000, "E: dough and filling"), "hamburger": (600, "E: bun and meat"),
 "tacos": (500, "U: 69-102 g"), "scone": (450, "F: biscuits 0.41-0.53"), "candy": (1300, "E: hard sugar"), "lollipop": (1300, "E: hard sugar"), "ice_cream": (550, "F: 0.54-0.62"), "jello_cup": (1000, "E: mostly water"),
 "canola_oil": (950, "F: 0.92; bottle"), "olive_oil_bottle": (1100, "F: 0.92; glass bottle E"), "vinegar": (1100, "E: water-like; glass bottle"), "lemonade": (1000, "F: 1.02"), "peanut_butter": (1100, "E: paste in a jar"),
 "wine_glass": (500, "I: 0.18-0.21 kg"), "baking_sheet": (700, "I: tin 34 x 24 cm 0.62, two sheets 1.21 kg"), "bottle_opener": (2500, "I: 0.07 kg; steel"), "can_opener": (2500, "I: 0.19 kg; steel"),
 "salsa": (1100, "E: sauce in a jar"), "spaghetti_box": (600, "E: dry pasta, packed"), "thermos": (1000, "as water_bottle"),
}
KEEP = {"chips": "F: 0.09-0.12", "sponge": "I: 0.02-0.03 kg", "cup": "disposable cups: 9-11 g (aigen: paper and ceramic mixed)", "ice_cube_tray": "I: 0.19 kg with lid", "basket": "I: 0.19-0.58 kg, already 0.19",
 "sandwich_bread": "U: slice 29 g, already 28", "straw": "about 1 g"}
