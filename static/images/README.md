# NutriBot Image Assets

Place local images here matching the `image_key` values returned by the API.
Images are served at `/static/images/{image_key}.png`

## Expected Image Keys

| File | Used For |
|---|---|
| `healthy_diet.png` | General nutrition, vegan, elderly |
| `weight_loss.png` | Weight loss plans |
| `weight_gain.png` | Weight gain / muscle gain |
| `muscle_gain.png` | Muscle building |
| `pcos.png` | PCOS nutrition guide |
| `diabetes.png` | Diabetes nutrition guide |
| `thyroid.png` | Thyroid nutrition guide |
| `heart_health.png` | BP, heart, cholesterol |
| `kidney.png` | Kidney disease |
| `bmi.png` | BMI analysis |
| `meal_plan.png` | Meal planning |
| `recipe.png` | Recipes |
| `food_compare.png` | Food comparison |
| `vitamins.png` | Vitamins & supplements |
| `hydration.png` | Hydration guide |
| `healthy_plate.png` | General/default |
| `exercise.png` | Exercise plans |

Images fail gracefully (hidden via `onerror`) if files are not present.
