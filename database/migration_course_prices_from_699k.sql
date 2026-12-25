-- Update the existing catalog to start at 699,000 VND. Match the preceding catalog prices.
UPDATE courses AS c
JOIN (
    SELECT 'tieng-anh-thuc-hanh' AS slug, 629000 AS old_price, 1990000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-thuc-hanh' AS slug, 1499000 AS old_price, 1990000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-co-ban' AS slug, 169000 AS old_price, 699000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-hang-ngay' AS slug, 189000 AS old_price, 749000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-nang-cao' AS slug, 229000 AS old_price, 799000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-tieu-hoc' AS slug, 249000 AS old_price, 899000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-thcs' AS slug, 319000 AS old_price, 999000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-thpt' AS slug, 379000 AS old_price, 1099000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-cong-so' AS slug, 239000 AS old_price, 849000 AS new_price
    UNION ALL
    SELECT 'luyen-toeic' AS slug, 449000 AS old_price, 1199000 AS new_price
    UNION ALL
    SELECT 'luyen-ielts' AS slug, 499000 AS old_price, 1990000 AS new_price
    UNION ALL
    SELECT 'luyen-ielts' AS slug, 1299000 AS old_price, 1990000 AS new_price
    UNION ALL
    SELECT 'kham-pha-tieng-anh-cung-be' AS slug, 479000 AS old_price, 699000 AS new_price
    UNION ALL
    SELECT 'kham-pha-tieng-anh-cung-be' AS slug, 1249000 AS old_price, 699000 AS new_price
    UNION ALL
    SELECT 'giao-tiep-co-ban-tre-em' AS slug, 169000 AS old_price, 699000 AS new_price
    UNION ALL
    SELECT 'tieng-anh-chuyen-nganh' AS slug, 319000 AS old_price, 999000 AS new_price
) AS rates ON rates.slug = c.slug AND rates.old_price = c.price
SET c.price = rates.new_price;
