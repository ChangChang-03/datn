-- Catalog prices in VND. Existing positive prices are preserved on repeat runs.
UPDATE courses
SET price = CASE slug
    WHEN 'tieng-anh-thuc-hanh' THEN 499000
    WHEN 'giao-tiep-co-ban' THEN 129000
    WHEN 'giao-tiep-hang-ngay' THEN 149000
    WHEN 'giao-tiep-nang-cao' THEN 179000
    WHEN 'tieng-anh-tieu-hoc' THEN 199000
    WHEN 'tieng-anh-thcs' THEN 249000
    WHEN 'tieng-anh-thpt' THEN 299000
    WHEN 'tieng-anh-cong-so' THEN 189000
    WHEN 'luyen-toeic' THEN 349000
    WHEN 'luyen-ielts' THEN 399000
    WHEN 'kham-pha-tieng-anh-cung-be' THEN 379000
    WHEN 'giao-tiep-co-ban-tre-em' THEN 129000
    WHEN 'tieng-anh-chuyen-nganh' THEN 249000
END
WHERE price = 0 AND slug IN (
    'tieng-anh-thuc-hanh', 'giao-tiep-co-ban', 'giao-tiep-hang-ngay',
    'giao-tiep-nang-cao', 'tieng-anh-tieu-hoc', 'tieng-anh-thcs',
    'tieng-anh-thpt', 'tieng-anh-cong-so', 'luyen-toeic', 'luyen-ielts',
    'kham-pha-tieng-anh-cung-be', 'giao-tiep-co-ban-tre-em', 'tieng-anh-chuyen-nganh'
);
