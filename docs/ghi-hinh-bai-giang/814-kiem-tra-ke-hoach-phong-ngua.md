# Kiểm tra kế hoạch phòng ngừa

**Giao tiếp khi xử lý sự cố khách hàng · Chương 5 · Bài 2 · Mã 814**  
**Thời lượng quay mục tiêu 10–12 phút**. Giáo viên giảng bằng tiếng Anh. Học viên chuyển thông tin sự cố thành một kế hoạch theo dõi có người chịu trách nhiệm, thời điểm, bằng chứng triển khai và chỉ số đánh giá.

## 0:00–0:55 · Mở bài từ một quyết định thực tế

[Giáo viên trước máy quay, cạnh ghi chú trong cuộc họp. Hiện câu “Add alerts soon. Check if they work.”]

**Teacher:** The export queue stalled yesterday. Operations wants to add an alert. Someone writes this in the meeting notes: “Add alerts soon. Check if they work.”

Imagine reading that note two weeks later. Who should add the alert? When should it be ready? What would tell you it helped? Write a quick answer to any one question. [Chờ 12 giây.]

Today we’ll turn that note into a prevention plan a colleague can carry out and review.

## 0:55–2:55 · Chuyển ghi chú thành hai cam kết

[Trên bảng có hai hàng. Giáo viên viết “Put the alert in place” và “Measure what changed”, rồi điền các cột.]

| Việc | Người thực hiện | Thời điểm | Bằng chứng hoặc chỉ số |
|---|---|---|---|
| Configure and test queue alerts | Operations | By Friday | One test alert logged with a timestamp |
| Review detection times | Support lead | After two weeks | Minutes from queue delay to detection |

**Teacher:** Let’s write the action first. “Operations will configure and test queue alerts by Friday.” We know who owns the work. “By Friday” gives the latest day to finish. A logged test alert is evidence that the configuration works in a test.

Now write the review as a second commitment. “After two weeks, the support lead will compare detection times with the previous two weeks.” The support lead owns this review. “After two weeks” puts the review later, after we’ve collected observations.

Read both lines. Point to the name of the owner, the time phrase and the verb. [Chờ 12 giây.] In a real handover, name an individual if the team needs one person to follow up.

## 2:55–4:45 · Làm rõ chỉ số bằng một ví dụ có giờ

[Giáo viên dựng ví dụ trên một trục thời gian. Dữ liệu là tình huống mô phỏng.]

- 14:04 · The queue stalls.
- 14:11 · Support first notices it.
- 14:15 · Support sends its first update.
- 14:24 · Service is restored.

**Teacher:** What is our detection time? Start at two oh four, when the queue stalls. Stop at two eleven, when support finds out. That’s seven minutes.

Now look at two fifteen. That was the first update to the customer. If we measure *time from detection to the first update*, the answer is four minutes. If our team instead defines response time from the moment of the delay, it would be eleven minutes. State the starting and ending events so both people calculate the same thing.

Suppose the next alert helps support detect a similar delay after three minutes. The drop is four minutes, from seven to three. That’s a useful observation. We’d compare several similar incidents over equal periods before deciding whether to keep the alert settings.

## 4:45–6:03 · Nghe và kiểm tra với ví dụ trong bài

[Giáo viên đọc phần tuần tự như đang bàn giao. Chỉ hiện câu hỏi trước lượt nghe đầu.]

**Teacher:** Listen for the answer to this question. What will indicate whether alerts help?

> Operations will introduce queue alerts by Friday. The support lead will assess their effectiveness after two weeks by reviewing detection times.

[Chờ 12 giây, rồi hiện lời thoại và đánh dấu hai mốc.]

**Teacher:** Detection times. “By Friday” belongs to introducing the alerts. Two weeks is the point at which the review takes place. “Assess their effectiveness” means check how well the alerts work. “By reviewing detection times” names the method. An alternative in everyday speech is “We’ll check how well they work by measuring how quickly we notice delays.”

## 6:03–8:40 · Thực hành rồi chữa theo tiêu chí

**Teacher:** You’re writing the follow-up note. Support can add the revised alert on Monday. Mia leads the review one month later. The team wants to check its response time from detection to the first customer update. Write two sentences. Include the action, who owns it, when it happens and how you would confirm the outcome.

[Hiện bốn mục cùng dữ kiện. Cho 55 giây viết. Giữ một nút gợi bằng lời “Pause here if you need more time.”]

**Teacher:** Here’s one way to write it.

> Support will enable the revised alert on Monday and record the result of a test alert. After one month, Mia will assess response times by comparing the minutes from first detection to the first customer update.

Now compare your answer. In sentence one, can you find both the action and something that proves it was done? In sentence two, underline the person who owns the review. Circle the time period. Finally, mark where the measurement starts and ends. If you wrote “Mia will check if it works,” add the measurement so someone else could reproduce it.

## 8:40–10:20 · Kiểm tra độc lập và chuyển sang dự án

**Teacher:** Two weeks after launch, you see a timestamp for a successful test alert. You also see that there was only one real incident. Which of these statements can you make? “The alert passed a test,” or “The alert always reduces detection times”? Explain your choice. [Chờ 15 giây.]

We can confirm the test. One real incident gives us one observation. Write that result with its scope, then say when you’ll review the next group of incidents. For example, “The test passed. We recorded one live incident, and we will review the timing again at the end of next month.”

Open the final project. Use these same two steps for its queue alert. First document that the alert is working. Then define how you’ll check whether it has improved response or detection in real use.

[Hiện lại hai dòng cam kết ở bảng. Giữ 6 giây để học viên đọc và ghi chép.]
