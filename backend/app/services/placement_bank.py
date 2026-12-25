"""Original campus English question bank. First choice is correct before shuffling."""
SKILLS = ("vocabulary", "grammar", "reading", "listening")
QUOTA = {"easy": 3, "medium": 4, "hard": 3}

READ = [
    "Library notice: From Monday, the main reading room will close at six instead of nine for repairs. The study room on Floor 2 stays open until ten. Bring your student card for entry.",
    "Dear interns, Our Friday workshop has moved online because the guest speaker cannot travel. Please upload a draft by noon on Thursday so your partner can comment before the workshop. If you have already sent it by email, you still need to upload it. Only the final version, due next Tuesday, will be graded. Sam",
    "Researchers found that students who voluntarily attended peer tutorials achieved higher marks than those who did not. However, attendees had also submitted more assignments before the tutorials began. After accounting for prior engagement, the difference in marks narrowed substantially. The authors recommend randomly allocating places in a follow-up trial before committing funds to a campus-wide scheme.",
]
AUDIO = [
    "Hi Anna, this is Ben. Our study group meets on Tuesday at four in the music room. Please bring your laptop. I'll bring the books.",
    "Thanks for offering to help at the careers fair. We expected you at nine, but the first bus arrives half an hour later, so come at nine thirty. Collect your badge from reception before going to the main hall. We have enough people to set up chairs. What we really need is someone to show visitors to the right tables.",
    "Our pilot reduced average waiting times, although we recruited mostly experienced staff. I would hesitate to extend it to all branches on that evidence alone. Let's repeat it with new recruits. If the time savings persist without a rise in errors, I'll support a wider launch. Otherwise we should revise the training first.",
]

ROWS = [
    ("Đồng nghĩa", "Which word means 'quick'?", "fast|late|slow|quiet", "Fast và quick đều có nghĩa là nhanh."),
    ("Trái nghĩa", "What is the opposite of 'empty'?", "full|open|large|clean", "Full là đầy, trái nghĩa với trống rỗng."),
    ("Trường học", "Where can you borrow books on campus?", "library|gym|canteen|stadium", "Library là thư viện, nơi cho mượn sách."),
    ("Kết hợp từ", "We need to ___ a decision today.", "make|do|put|set", "Cụm make a decision nghĩa là đưa ra quyết định."),
    ("Ngữ cảnh", "The tutor gave detailed ___ on my essay so I could improve it.", "feedback|permission|attendance|equipment", "Feedback là nhận xét giúp cải thiện bài viết."),
    ("Công việc", "A person applying for a vacancy is an ___.", "applicant|auditor|employer|owner", "Applicant là ứng viên ứng tuyển."),
    ("Trái nghĩa", "Which verb is opposite in meaning to 'expand'?", "shrink|extend|enlarge|spread", "Shrink là thu nhỏ, ngược với mở rộng."),
    ("Từ học thuật", "The findings are tentative. They are ___.", "provisional|definitive|irrelevant|fabricated", "Tentative chỉ kết luận tạm thời, chưa chắc chắn."),
    ("Sắc thái nghĩa", "The grant will ___ the impact of rising costs, though it cannot eliminate it.", "mitigate|magnify|conceal|trigger", "Mitigate là làm giảm bớt tác động."),
    ("Lập luận", "Independent records ___ her account by confirming every detail.", "corroborated|undermined|distorted|superseded", "Corroborate là củng cố lời kể bằng bằng chứng."),
    ("Hiện tại đơn", "Mai ___ to class every day.", "walks|walk|walking|have walked", "Chủ ngữ ngôi ba số ít thêm s vào walk."),
    ("Giới từ", "The class starts ___ 8 a.m.", "at|in|on|by the", "Dùng at trước giờ cụ thể."),
    ("So sánh", "This quiz is ___ than the last one.", "easier|easiest|easy|more easy than", "Than đi với dạng so sánh hơn easier."),
    ("Hiện tại hoàn thành", "I ___ here since 2022 and still live here.", "have lived|live|am living|had lived", "Since chỉ mốc bắt đầu và hành động còn tiếp diễn đến hiện tại."),
    ("Câu điều kiện", "If I had more free time now, I ___ a club.", "would join|will join|joined|had joined", "Điều kiện loại hai dùng would và động từ nguyên thể."),
    ("Bị động", "The results ___ by the dean yesterday.", "were announced|announced|are announcing|have announced", "Quá khứ bị động số nhiều dùng were và phân từ hai."),
    ("Mệnh đề quan hệ", "The student ___ laptop was stolen reported it.", "whose|who|which|whom", "Whose biểu thị sở hữu trước danh từ laptop."),
    ("Đảo ngữ", "Rarely ___ such a thorough review.", "have I seen|I have seen|I saw|I did see", "Rarely ở đầu câu yêu cầu đảo trợ động từ lên trước chủ ngữ."),
    ("Điều kiện hỗn hợp", "Had she accepted the offer last year, she ___ in Paris now.", "would be working|would have worked|will work|had worked", "Điều kiện quá khứ dẫn đến kết quả giả định ở hiện tại."),
    ("Giả định", "The panel insisted that the report ___ revised before publication.", "be|is being to|has been to|being", "Insist mang nghĩa yêu cầu dùng giả định với be nguyên thể."),
    ("Đọc giờ", "When will the main room close?", "6 pm|9 pm|10 pm|2 pm", "Six là giờ đóng cửa mới."),
    ("Địa điểm", "Where can students study at 8 pm?", "Floor 2|Main reading room|Ground floor cafe|Outside the entrance", "Phòng ở tầng hai mở đến 10 giờ tối."),
    ("Yêu cầu", "What must students bring?", "Student ID|A book|A ticket|A laptop", "Student card là thẻ sinh viên."),
    ("Nguyên nhân", "Why will the workshop be online?", "Travel constraints|A power cut|Low attendance|An exam", "Diễn giả không thể đi lại."),
    ("Hạn nộp", "When is the draft due?", "Thursday noon|Tuesday evening|Friday noon|Monday morning", "By noon on Thursday là hạn nộp bản nháp."),
    ("Quy trình", "What must interns who emailed a draft do?", "Upload it too|Wait for a grade|Skip the workshop|Email it again", "Email không thay thế bước tải lên."),
    ("Mục đích", "Why send a draft early?", "To get peer comments|To secure a grade|To book a seat|To invite the speaker", "Bạn học cần thời gian góp ý trước buổi học."),
    ("Yếu tố nhiễu", "What complicates a causal interpretation?", "Prior engagement differed|Everyone attended|Marks were missing|Participation was compulsory", "Nhóm dự học đã tích cực hơn từ trước."),
    ("Diễn giải dữ liệu", "What happened after adjustment?", "The gap decreased|The gap doubled|The groups reversed rankings|All grades fell", "Narrowed substantially nghĩa là thu hẹp đáng kể."),
    ("Suy luận", "Which policy best reflects the authors' view?", "Test more rigorously first|Expand immediately|End all tutorials|Exclude engaged learners", "Tác giả muốn thử nghiệm ngẫu nhiên trước khi mở rộng."),
    ("Nghe ngày", "On which day does the group meet?", "Tuesday|Thursday|Friday|Sunday", "Ben nhắc ngày thứ Ba."),
    ("Nghe giờ", "What time is the meeting?", "Four|Five|Three|Six", "At four nghĩa là lúc bốn giờ."),
    ("Nghe chi tiết", "What should Anna bring?", "A laptop|Books|A guitar|Lunch", "Ben mang sách còn Anna mang máy tính."),
    ("Thay đổi lịch", "When should the volunteer arrive?", "9:30|9:00|8:30|10:30", "Giờ đến mới là chín rưỡi."),
    ("Nguyên nhân", "Why was the start time changed?", "Bus schedule|Room repairs|A missing badge|Bad weather", "Chuyến xe đầu tiên đến muộn hơn dự kiến."),
    ("Trình tự", "Where should the volunteer go first?", "Reception|Main hall|Bus station|Dining room", "Nhận thẻ tại quầy lễ tân trước."),
    ("Nhiệm vụ", "What help is needed most?", "Directing visitors|Moving chairs|Selling tickets|Printing badges", "Đã đủ người xếp ghế, cần người hướng dẫn khách."),
    ("Thái độ", "Why is the speaker cautious?", "Staff may be unrepresentative|No time was saved|Errors doubled|All branches refused", "Nhân viên thử nghiệm chủ yếu đã có kinh nghiệm."),
    ("Đề xuất", "What is proposed next?", "Test with new staff|Hire only experts|Close a branch|Launch everywhere", "New recruits là nhân viên mới."),
    ("Điều kiện", "What would justify expansion?", "Faster work with no extra errors|Speed at any cost|More experienced hires|Lower training costs alone", "Chỉ mở rộng nếu vẫn tiết kiệm thời gian mà không tăng lỗi."),
]


def seed():
    for i, (topic, prompt, options, explanation) in enumerate(ROWS):
        skill = SKILLS[i // 10]
        group = 0 if i % 10 < 3 else 1 if i % 10 < 7 else 2
        source = READ[group] if skill == "reading" else AUDIO[group] if skill == "listening" else ""
        yield dict(skill=skill, topic=topic, prompt=prompt, difficulty=list(QUOTA)[group],
                   source=source, choices=options.split("|"), answer=0, explanation=explanation)
