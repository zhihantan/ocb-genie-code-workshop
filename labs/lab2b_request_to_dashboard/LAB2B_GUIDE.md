# Lab 2B · From business request to AI/BI dashboard (40 min)

**Track:** Data Analytics, and Data Science or Data Governance colleagues who build reports.

**OCB use case covered:** *Automatically build dashboards on AI/BI (end-to-end process automation)*: requirement definition → data preparation → dataset creation → dashboard development → access management → operations.

| Before (today) | With Genie Code |
|---|---|
| Translate the request into a spec by hand | Genie Code turns the request into a spec mapped to governed measures |
| Write and tune SQL for every chart | It builds datasets on the metric view and lays out the pages |
| Re-implement KPI definitions in each report | One definition in a Unity Catalog metric view, reused by dashboards, Genie Agents and Genie One |
| Set up refresh and checks by hand each month | Schedules, subscriptions and a Genie Code scheduled task that reviews the dashboard for you |

## Setup (3 min)

- Approval mode: **Auto-approve** is fine. The dashboard agent still asks before it creates or changes dashboard elements, and publishing always needs your approval.
- Check that the skill **`ocb-dashboard-standards`** is registered (Start Here, setting 3).
- Read **`business_request.md`** in this folder (2 min). It is the request you are going to deliver.

---

## Step 1 · Request → technical spec (5 min)

Open **full-page Genie Code**: on the workspace home page select **✨ Code** in the prompt box, or click **Maximize** in the panel.

```
@business_request.md Turn this request into a dashboard specification that uses the metric view @mv_loan_portfolio: each KPI with the exact measure it uses, the pages and charts (type, measure, dimension), the filters, and a list of open questions for the business owner. Don't build anything yet.
```

> 🇻🇳 `@business_request.md Hãy chuyển yêu cầu này thành đặc tả dashboard dùng metric view @mv_loan_portfolio: mỗi KPI dùng measure nào, các trang và biểu đồ (loại biểu đồ, measure, dimension), các bộ lọc, và danh sách câu hỏi cần xác nhận với phía nghiệp vụ. Chưa xây dựng gì cả.`

(If `@business_request.md` is not offered in the list, paste the text of the request instead.)

✅ **What good looks like**
- Every KPI maps to an existing measure: `outstanding_vnd`, `npl_ratio`, `active_loans`, `disbursed_amount_vnd`. **No new NPL formula.**
- Dimensions: `snapshot_month`, `region`, `product_name`, `channel`, `branch_name`, `dpd_bucket`.
- Open questions, for example: is the digital share measured by amount or by number of loans; which group holds the risk committee audience; and how regional managers will see only their region (a Unity Catalog row filter, or one dashboard per region?). The branch threshold (50 billion VND) is already in the request, so it should appear in the spec, not as a question.

---

## Step 2 · Build the dashboard (15 min)

Go to **Dashboards → Create dashboard**. In the Genie Code box in the middle of the empty canvas:

```
Build the dashboard from the specification in my previous chat, using @mv_loan_portfolio and following @ocb-dashboard-standards. Two pages: Overview and Branches & digital.
```

> 🇻🇳 `Xây dựng dashboard theo đặc tả trong cuộc trò chuyện trước, dùng @mv_loan_portfolio và tuân theo @ocb-dashboard-standards. Hai trang: Tổng quan, và Chi nhánh & kênh số.`

(Chats follow you across pages. If the spec is not picked up, paste it into the prompt.)

Answer its clarifying questions, **Allow** its steps, and **keep this browser tab open** while it works: switching tabs stops the agent.

✅ **What good looks like.** Datasets built on the metric view; four KPI counters; a 24-month trend of outstanding and NPL ratio; NPL ratio by region and by product; the DPD bucket split; a top-10 branch table; global filters for month, region, product and channel; a footnote with the source and definitions.

---

## Step 3 · Verify the numbers (5 min)

Set the month filter to **November 2026** and compare with the reference values:

| KPI (Nov 2026) | Expected |
|---|---|
| Outstanding (dư nợ) | **8,910.2 tỷ** VND |
| NPL ratio (tỷ lệ nợ xấu) | **3.00%** |
| Active loans | **146,216** |
| Disbursed in the month (giải ngân) | **707.8 tỷ** VND |
| NPL ratio, Digital instant loan | **7.81%** (Salary-based loan: 1.88%) |
| Highest-NPL region | **Mekong Delta, 3.95%** |

Then ask:

```
For the NPL ratio counter, show the exact query behind it and explain how it is computed. Does it use the npl_ratio measure of mv_loan_portfolio?
```

> 🇻🇳 `Với ô KPI tỷ lệ nợ xấu, cho tôi xem câu truy vấn phía sau và giải thích cách tính. Nó có dùng measure npl_ratio của mv_loan_portfolio không?`

💡 Trust, then verify. Because the KPI is defined once in the metric view, the dashboard, a Genie Agent and Genie One all give the **same** number.

---

## Step 4 · Insights and polish (5 min)

```
What are the three most important messages on this dashboard for the risk committee? Add them in a text widget at the top of the Overview page, then beautify the dashboard following @ocb-dashboard-standards.
```

> 🇻🇳 `Ba thông điệp quan trọng nhất trên dashboard này cho Ủy ban Rủi ro là gì? Thêm chúng vào một text widget ở đầu trang Tổng quan, sau đó làm đẹp dashboard theo @ocb-dashboard-standards.`

✅ **What good looks like** (in some form):
1. The **digital instant loan** NPL ratio climbed from about 4.8% (spring 2026) to **7.8%** in November: the loans from the Tết 2026 campaign are going bad.
2. **Mekong Delta** has the highest NPL ratio (3.95%), and several of the top-10 branches are there.
3. The book grew to **8,910 tỷ** (+11% year on year) with a stable overall NPL ratio of about **3.0%**.

---

## Step 5 · Share and operate (5 min, flex step)

Running late? Finish Step 4 first: the facilitator shows this step during the wrap-up.

1. **Publish** (Genie Code asks for your approval, by design). Note the two credential options:
   - *Embed credentials*: viewers see the data as the publisher, and queries share a cache. This suits a fixed audience the data owner has approved.
   - *Viewer credentials*: every viewer's own Unity Catalog permissions, row filters and masks apply. This suits *"managers see only their region"*.
2. **Share**: open the share dialog and see how you would grant **CAN VIEW** to a **group** (don't share broadly in the workshop).
3. **Schedule**: add a monthly schedule on the 2nd at 08:00 Asia/Ho_Chi_Minh and subscribe yourself. Delete the schedule at the end of the session unless you want the monthly e-mail.

---

## Stretch goals

- **A Genie Code scheduled task** that reviews the dashboard for you (OCB's *operations* step):

  ```
  Create a Genie Code scheduled task that runs on the 2nd of every month at 09:00 Asia/Ho_Chi_Minh, reviews this dashboard for the latest month, and e-mails me a five-line summary only if the NPL ratio rose by more than 0.2 percentage points month on month.
  ```

  > 🇻🇳 `Tạo một scheduled task của Genie Code chạy lúc 09:00 ngày 2 hằng tháng (giờ Asia/Ho_Chi_Minh), xem xét dashboard này cho tháng gần nhất và chỉ gửi e-mail tóm tắt 5 dòng cho tôi nếu tỷ lệ nợ xấu tăng hơn 0,2 điểm phần trăm so với tháng trước.`

  Scheduled tasks run as you and use your Genie allowance every time they run, so **delete it** at the end of the session (full-page Genie Code → **Schedules**).
- **Vintage page:** *"Add a page with the NPL ratio by disbursement quarter for the digital instant loan."* The metric view has no vintage, so Genie Code has to write a custom dataset from `loan_accounts` and the performance tables. Ask it to reconcile that dataset with the metric view for November 2026.
- **Business users:** if your workspace offers it, add Genie to the published dashboard so viewers can ask follow-up questions, then find the dashboard in **Genie One**.
- **Promote across environments:** *"Export this dashboard definition to my Git folder so it can be deployed to PILOT and PROD with a bundle."*

## Debrief (facilitator, 2 min)

- Which of the six steps in OCB's process did Genie Code automate, and which stayed with you? (Sign-off on definitions, access and publishing stay human, by design.)
- What would you put in a workspace skill so every department builds dashboards the same way?
