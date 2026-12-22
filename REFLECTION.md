# Reflection notes

Short, honest answers in your own words are enough.

1. **Expectation:** what did I expect about discounts and data quality when I collected this data?

   I expected the data to be mostly correct, because my crawler ran without errors and the prices
   looked normal when I scrolled through the CSV. [I expected discounts to be similar across
   categories / I expected fresh food to have the most sales — change to what you really thought.]

2. **Result:** what does the README show, in my own words?

   Snacks & Candy had the most products on sale (48.2%), then Cheese & Deli (43.5%) and Frozen
   (36.9%). When a product was on sale, the discount was usually about 21-25% in every category,
   except Seafood (14.1%). About 1% of the prices (18 of 1,590) could not be trusted and were not
   counted as sales.

3. **Surprise:** what differed from what I expected, and why?

   The wrong prices did not look wrong. Tortillas selling for $4.19 had a "regular price" of $28.99,
   which made them look 86% off. My parser saved a "2 for $7.50" offer as if one bag normally cost
   $7.50. This happened because the parser took the first price it found near the product, not
   the product's own regular price. [Add whether this surprised you, and why.]

4. **Data quality:** which problem mattered most? How would it change the answer if I ignored it?

   Untrusted regular prices mattered most, because they create fake discounts. Ignoring them would
   count 519 products on sale instead of 501, and Snacks & Candy would go from 96 to 104. The
   average discount in Fresh Fruits & Vegetables would be 28.5% instead of 25.4%. A bigger
   problem is that my rules only catch prices that look clearly wrong. A wrong price that looks
   like a normal 30% discount is not caught, so I do not know the real error rate.

5. **My part:** what did I check, change or add myself? What did AI do?

   I wrote the crawler and collected the data from the FreshCo store. I chose the question and
   decided to use only my own data, not my team's work. The pipeline code, the tests, the SQL
   queries, the chart, the rules for finding wrong prices, the README, the web app.


   An AI assistant (Claude) : Helped my whenever I was stuck on something when making this pipeline. It also helped me to find and mitigate the errors as well as better understand the requiremetns. 

6. **Belief revision:** what did I think about data work before, and what do I think now?

   Before I thaught that the data can be used directly for the pipeline but once I beagne working I found that there were lot of errors in the data like duplicated or missing entries which needed to be fixed. Now I think that data that loads without errors can still be wrong, and that checking the data takes as much work as collecting it.

7. **Career link:** which skill here do I want to practise next, and how?

   I want to practise data validation, because it decides whether an analysis can be trusted.
   And as a data analyst its my job to make the data that I have gathered trustable and usable for insightes hence working in the long run for project support.

8. **Next change:** how would I change my first parser to prevent these errors?

   - Read the regular price only from the product's own price element, not from anywhere on the
     page, so another product's price cannot be picked up.
   - Save multi-buy and points offers in their own fields instead of as the regular price.
   - Check each product before saving it: the sale price must not be above the regular price,
     and a discount over 60% should be flagged.
   - Save the page HTML with each product so any price can be checked later.
