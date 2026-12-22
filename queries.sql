-- Step 6: analysis of the products table (corrected prices; raw_ columns hold the old ones).

-- name: products_per_category
SELECT category, COUNT(*) AS products
FROM products
GROUP BY category
ORDER BY products DESC;

-- name: share_on_sale
-- Which categories have the most products on sale?
SELECT category,
       COUNT(*) AS products,
       SUM(on_sale) AS on_sale,
       ROUND(100.0 * AVG(on_sale), 1) AS pct_on_sale
FROM products
GROUP BY category
ORDER BY pct_on_sale DESC;

-- name: average_discount
-- Among products on sale, which categories have the biggest discounts?
SELECT category,
       COUNT(*) AS on_sale,
       ROUND(AVG(discount_pct), 1) AS avg_discount_pct
FROM products
WHERE on_sale = 1
GROUP BY category
ORDER BY avg_discount_pct DESC;

-- name: biggest_discounts
SELECT name, category, price, salePrice, discount_pct
FROM products
WHERE on_sale = 1
ORDER BY discount_pct DESC, name
LIMIT 10;

-- name: corrections_by_rule
-- Which rule in correct.py flagged each untrusted regular price?
SELECT correction AS rule, COUNT(*) AS products
FROM products
WHERE was_corrected = 1
GROUP BY correction
ORDER BY products DESC;

-- name: effect_of_corrections
-- How much would the parsing errors have changed the answer?
SELECT category,
       SUM(was_corrected) AS corrected,
       SUM(raw_on_sale) AS raw_on_sale,
       SUM(on_sale) AS on_sale,
       ROUND(AVG(CASE WHEN raw_on_sale = 1 THEN raw_discount_pct END), 1) AS raw_avg_discount,
       ROUND(AVG(CASE WHEN on_sale = 1 THEN discount_pct END), 1) AS avg_discount
FROM products
GROUP BY category
ORDER BY corrected DESC;
