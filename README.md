## Demo Video

A quick walkthrough of the full flow: registering, booking tickets (for one or more people), paying with Razorpay, and checking in at the gate.

https://drive.google.com/drive/folders/1NVNF2BSqogLJcGEDy_G8cj33YwppSO-z?usp=drive_link


# Event Management Platform

A simple event booking app I built on **Frappe Framework v16** with a **Vue 3** frontend (using **Frappe UI**) and **Razorpay** for online payments.

Organizers set up events, ticket types and add-ons, then keep an eye on registrations and revenue. Attendees browse events, book tickets for themselves or a group, pay online and get QR tickets. Gate staff scan those QR codes at the door to check people in.

## Screenshots

### Attendee side

**Register** – attendees sign in or create a public Frappe account before booking.

 <img width="1550" height="930" alt="image" src="https://github.com/user-attachments/assets/058b75d9-e392-4d29-9a2f-ac133f6c8538" />


**Upcoming Events** – all published events in one place.

<img width="1400" height="840" alt="image" src="https://github.com/user-attachments/assets/71002512-51bc-4c54-952a-944581c77c98" />


**Event Details** – venue, dates, ticket types with live availability, and optional add-ons.

<img width="896" height="1359" alt="image" src="https://github.com/user-attachments/assets/95b3e9b3-adc8-424a-aceb-1bc345914331" />


**Book a Ticket** – pick a ticket, choose how many people you're booking for, tick any add-ons, and see the order total update as you go. *(Screenshot to be refreshed with the multi-person form.)*

<img width="1096" height="1092" alt="image" src="https://github.com/user-attachments/assets/2a9070bc-2674-4576-b7a5-1875af4c2494" />


**Event Pass** – the QR ticket, which can be printed or downloaded.

<img width="1065" height="1120" alt="image" src="https://github.com/user-attachments/assets/ab4a9b78-4852-4012-98cd-ab71488609d7" />


**My Registrations** – every booking in one list, with payment status and options to view the ticket or cancel.

<img width="1400" height="840" alt="image" src="https://github.com/user-attachments/assets/8e3f13cf-0696-4607-aa38-8c62fa8d75cb" />


### Organizer side

**Organizer Dashboard** – event totals, registrations, check-ins, revenue and monthly trends, plus the latest registrations.

<img width="1204" height="1006" alt="image" src="https://github.com/user-attachments/assets/3c30d00d-ebdb-46e3-b08f-60c90b4efdb3" />


**Check-in Report** – attendance numbers, a per-event filter, attendee details and CSV export.

<img width="1288" height="938" alt="image" src="https://github.com/user-attachments/assets/7ffc02bf-0727-4472-9317-4f5532631883" />


### Gate staff side

**Gate Scanner** – staff scan a ticket's QR code or check someone in manually.

<!-- add Gate Scanner screenshot here -->


## What it does

- Create and publish events
- Set up multiple ticket types with their own prices and capacity
- Offer optional add-ons (lunch, t-shirts, etc.) with prices and stock limits
- Save attendee details (name, email, phone) when someone registers
- **Book tickets for more than one person in a single booking**, with each person's details captured
- Register attendees and work out the total automatically (ticket price x number of people, plus add-ons)
- **Pay online with Razorpay**, with payment verification before a booking is confirmed
- Generate a unique QR code for every registration (and for every person in a group booking)
- View, print and download tickets
- Let attendees view and cancel eligible bookings
- Check ticket capacity and add-on stock at booking time, including the full group size
- Show organizers a dashboard with registration and revenue numbers
- Show check-in reports and export attendee details as CSV
- Check people in by scanning a QR code or manually
- Block duplicate check-ins

## DocTypes

The backend is built around the following DocTypes.

### 1. Managed Event

The main event record.

- Title and description
- Venue
- Start and end date/time
- Registration deadline
- Event status
- Organizer

### 2. Event Ticket Type

The ticket options for an event. An event can have as many ticket types as you like.

- Ticket name and description
- Linked event
- Price
- Capacity

### 3. Event Add-on

Optional extras attendees can pick while booking.

- Add-on name and description
- Linked event
- Price
- Available stock

### 4. Event Attendee

The attendee profile created when someone registers on the Register page.

- Name
- Email
- Phone number

This profile is what the browser's attendee ID and access token refer to when attendees view their registrations.

### 5. Event Registration

One record per booking.

- Booking attendee details (the person who made the booking)
- Linked event and selected ticket type
- Number of tickets (people covered by the booking)
- Ticket price, add-on amount and total amount
- Payment status, Razorpay order and payment IDs, and registration status
- QR code token(s)
- Check-in information

Each ticket holder gets their own QR token, which is what gets verified at the gate.

### 6. Event Registration Add-on

A child table inside Event Registration. It holds the add-ons the attendee picked, along with their details and amounts.



## Frontend Pages


### Attendee pages

| Page | Route | What it's for |
|---|---|---|
| Register | `/event_management/register` | Sign in or create a public Frappe account |
| Events | `/event_management/events` | Browse published events |
| Event Details | `/event_management/event/:name` | See event info, tickets and add-ons |
| Book a Ticket | `/event_management/book-ticket/:name` | Choose a ticket, number of people and add-ons, then pay with Razorpay |
| My Registrations | `/event_management/my-registrations` | View and manage your bookings |
| Ticket | `/event_management/ticket/:name` | View, print or download the QR ticket(s) |

### Organizer and gate staff pages

| Page | Route | What it's for |
|---|---|---|
| Organizer Dashboard | `/event_management/dashboard` | Totals, registrations, revenue and monthly trends |
| Check-in Report | `/event_management/checkin-report` | Attendance details and CSV export |
| Gate Scanner | `/event_management/gate-scanner` | Scan QR tickets or check people in manually |

The dashboard and check-in report need a Frappe login. Organizers see events assigned to them; System Managers and the Administrator account can see all events.


## Payments (Razorpay)

Online payments are handled through **Razorpay**.

1. When the attendee confirms their booking, the backend creates a Razorpay order for the total amount.
2. The Razorpay checkout opens in the app and the attendee pays.
3. The backend verifies the payment signature returned by Razorpay.
4. On success the payment status is updated and the registration is confirmed, so QR tickets become available. Failed or abandoned payments stay unconfirmed.



## Gate Scanner

The gate scanner is for staff at the entrance, and it needs the **Gate Staff** role. There are two ways to check someone in:

- **QR scan:** scan the QR code on the attendee's ticket (powered by `html5-qrcode`).
- **Manual check-in:** if a QR code won't scan, or the attendee can't show their ticket, search for their registration and check them in by hand.

Either way, the system verifies the registration and records the check-in. If the ticket has already been used, the second check-in is blocked. In a group booking, each person's ticket is checked in on its own. Checked-in attendees then show up in the organizer's Check-in Report.


## Booking and check-in flow

1. The organizer creates an event in Frappe Desk.
2. Ticket types and optional add-ons are set up for it.
3. An attendee browses the published events.
4. They pick a ticket type, the number of people and any add-ons.
5. The system checks ticket capacity (for the whole group) and add-on stock.
6. The registration is created and the total is calculated.
7. The attendee pays through Razorpay and the payment is verified.
8. A unique QR code is generated for each person on the booking.
9. The attendee opens their tickets from My Registrations.
10. At the event, gate staff scan each QR code or check the attendee in manually.
11. The system verifies the ticket and stops duplicate check-ins.

Attendees can cancel an eligible registration any time before the event starts, as long as nobody on it has already checked in.
