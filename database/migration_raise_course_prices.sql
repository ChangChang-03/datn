-- Reprice courses using the previous catalog rates. Preserve independently edited prices.
UPDATE courses AS c
JOIN (
    SELECT 'tieng-anh-thuc-hanh' AS slug, 499000 AS old_price, 629000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-co-ban' AS slug, 129000 AS old_price, 169000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-hang-ngay' AS slug, 149000 AS old_price, 189000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-nang-cao' AS slug, 179000 AS old_price, 229000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-tieu-hoc' AS slug, 199000 AS old_price, 249000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-thcs' AS slug, 249000 AS old_price, 319000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-thpt' AS slug, 299000 AS old_price, 379000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-cong-so' AS slug, 189000 AS old_price, 239000 AS new_price
    UNION ALL
    SELECT 'luyen-toeic' AS slug, 349000 AS old_price, 449000 AS new_price
    UNION ALL
    SELECT 'luyen-ielts' AS slug, 399000 AS old_price, 499000 AS new_price
    UNION ALL
    SELECT 'kham-pha-tieng-anh-cung-be' AS slug, 379000 AS old_price, 479000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-co-ban-tre-em' AS slug, 129000 AS old_price, 169000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-chuyen-nganh' AS slug, 249000 AS old_price, 319000 AS new_price
) AS rates ON rates.slug = c.slug AND rates.old_price = c.price
SET c.price = rates.new_price;
