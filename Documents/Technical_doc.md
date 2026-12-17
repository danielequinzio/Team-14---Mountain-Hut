# Mountain Hut

> A software system supporting the activities of a mountain hut.

## Contents

- [Overview](#overview)
- [The problem](#the-problem)
- [Purpose](#purpose)
- [Roles](#roles)
- [Development](#development)
  - [Architecture](#architecture)
  - [Tech stack](#tech-stack)
  - [Backend structure](#backend-structure)
  - [Database](#database): [`user`](#user), [`table`](#table), [`menu`](#menu), [`slot`](#slot), [`slot_table`](#slot_table), [`booking`](#booking), [`booking_table`](#booking_table), [`booking_requirement`](#booking_requirement), [`pwd_reset`](#pwd_reset), [`hike`](#hike), [`point`](#point), [`hike_point`](#hike_point), [`party_member`](#party_member), [`notification`](#notification)
- [Backend EndPoint](#backend-endpoint)
  - [Authentication](#authentication)
  - [Routes](#routes): [`GET /slot`](#get-slot), [`GET /slot/{id}`](#get-slotid), [`GET /availability`](#get-availability), [`POST /booking`](#post-booking), [`GET /booking`](#get-booking), [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id), [`DELETE /booking/{booking_id}`](#delete-bookingbooking_id), [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id), [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id), [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id), [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables), [`POST /register`](#post-register), [`POST /login`](#post-login), [`POST /token`](#post-token), [`POST /logout`](#post-logout), [`GET /users/me`](#get-usersme), [`POST /auth/forgot-password`](#post-authforgot-password), [`POST /auth/reset-password`](#post-authreset-password), [`POST /auth/change-password`](#post-authchange-password), [`GET /profileCheck`](#get-profilecheck), [`GET /hikers/search`](#get-hikerssearch), [`POST /registerHiker`](#post-registerhiker), [`POST /registerGuest`](#post-registerguest), [`DELETE /guests/{guest_id}`](#delete-guestsguest_id), [`GET /tables`](#get-tables), [`POST /tables`](#post-tables), [`GET /menus`](#get-menus), [`GET /menus/{id}`](#get-menusid), [`POST /menus`](#post-menus), [`PATCH /menus/{id}`](#patch-menusid), [`DELETE /menus/{id}`](#delete-menusid), [`GET /slots`](#get-slots), [`GET /slots/week`](#get-slotsweek), [`GET /slots/{id}`](#get-slotsid), [`POST /slots`](#post-slots), [`POST /slots/{id}/tables`](#post-slotsidtables), [`POST /slots/{id}/copy`](#post-slotsidcopy), [`POST /slots/week/copy`](#post-slotsweekcopy), [`PUT /slots/{id}/menu`](#put-slotsidmenu), [`DELETE /slots/{id}/menu`](#delete-slotsidmenu), [`POST /hike`](#post-hike), [`GET /hike/mine`](#get-hikemine), [`PUT /hike/{hike_id}/party`](#put-hikehike_idparty), [`POST /hike/{hike_id}/safeArrival`](#post-hikehike_idsafearrival), [`GET /hike/popular`](#get-hikepopular), [`POST /hike/popular`](#post-hikepopular), [`POST /hike/popular/copy`](#post-hikepopularcopy), [`GET /hike/active`](#get-hikeactive), [`GET /hike/overdue`](#get-hikeoverdue), [`POST /hike/{hike_id}/overdue/ack`](#post-hikehike_idoverdueack), [`GET /point`](#get-point), [`POST /point`](#post-point), [`POST /point/custom`](#post-pointcustom)
  - [Objects](#objects): [`Table`](#table-object), [`TableCreate`](#tablecreate-object), [`MenuCreate`](#menucreate-object), [`MenuPatch`](#menupatch-object), [`SlotMenuUpdate`](#slotmenuupdate-object), [`PublicMenu`](#publicmenu-object), [`Slot`](#slot-object), [`SlotListItem`](#slotlistitem-object), [`SlotCreate`](#slotcreate-object), [`SlotTablesAdd`](#slottablesadd-object), [`CopySlotRequest`](#copyslotrequest-object), [`CopyWeekScheduleRequest`](#copyweekschedulerequest-object), [`SlotAvailability`](#slotavailability-object), [`SlotDetail`](#slotdetail-object), [`SlotTableInfo`](#slottableinfo-object), [`BookingCreate`](#bookingcreate-object), [`BookingRequirementCreate`](#bookingrequirementcreate-object), [`BookingUpdate`](#bookingupdate-object), [`BookingResponse`](#bookingresponse-object), [`BookingDetails`](#bookingdetails-object), [`SlotBooking`](#slotbooking-object), [`BookingTableReassignment`](#bookingtablereassignment-object), [`AvailabilityResponse`](#availabilityresponse-object), [`RegisterRequest`](#registerrequest-object), [`RegisterRequestEmployee`](#registerrequestemployee-object), [`Guest`](#guest-object), [`LoginRequest`](#loginrequest-object), [`UserPublic`](#userpublic-object), [`UserBookingCreation`](#userbookingcreation-object), [`HikerSearchResult`](#hikersearchresult-object), [`TokenResponse`](#tokenresponse-object), [`ResetPasswordRequest`](#resetpasswordrequest-object), [`ChangePasswordRequest`](#changepasswordrequest-object), [`HikeCreate`](#hikecreate-object), [`HikeCopy`](#hikecopy-object), [`PopularHikeCreate`](#popularhikecreate-object), [`PartyDetails`](#partydetails-object), [`PartyMemberCreate`](#partymembercreate-object), [`HikePublic`](#hikepublic-object), [`PartyMemberPublic`](#partymemberpublic-object), [`PopularHikePublic`](#popularhikepublic-object), [`ActiveHikePublic`](#activehikepublic-object), [`OverdueHikePublic`](#overduehikepublic-object), [`PointCreate`](#pointcreate-object), [`PointPublic`](#pointpublic-object)
  - [Errors](#errors)

## Overview

**Mountain Hut** is a web-based system that supports the day-to-day operations of an alpine mountain hut. These huts are simple hospitality facilities that offer shared sleeping spaces, communal dining, basic food and shelter. Hikers use them as day-trip destinations, overnight stops on longer routes, or bases for further hikes. They are often owned by alpine clubs or public bodies and run by a warden with a small staff.

## The problem

Huts work under tight constraints:

- **Limited resources**: space, supplies and energy restrict what the hut can offer, and staff must split their time between serving guests and preparing for later arrivals.
- **Changing demand**: weather and mountain conditions change visitors' plans, and meal times can bring many arrivals at once.
- **Scattered information**: requests come in through web, phone, messages and in person. When those records are scattered, staff can miss changes, misread a party's needs, or commit to more than the hut can handle.

## Purpose

The system gives hikers and the hut team one shared, up-to-date source of information:

- **For visitors**: more confidence when planning their stop and adapting their journey.
- **For hut staff**: better use of limited resources and fewer misunderstandings when plans change.

## Roles

| Role         | Description                                                           |
|--------------|-----------------------------------------------------------------------|
| **User**     | Anyone accessing the public web pages.                                |
| **Hiker**    | A registered visitor, acting alone or as the contact person for a party. |
| **Warden**   | Manages the hut and makes operational decisions. Can also act as an employee. |
| **Employee** | Handles the hut's daily operations.                                   |

Inside the project there are some seed data including some users:

|role|email|pwd|
|----|----|----|
|warden|wardermh14@gmail.com|warden|
|Employee|giulia.ferrero@rifugio.example|employee|
|Hiker|anna.rossi@mail.example|hiker|
|Hiker|paolo.bianchi@mail.example|hiker|

## Development

The project is developed with **Scrum** in two-week sprints.


### Architecture

```mermaid
flowchart LR
    C[Web Client <br/> React] -- HTTP + JSON --> A[FastAPI app<br/>backend/app/]
    A -- SQLModel / SQLAlchemy --> D[(SQLite<br/>backend/MountainHut.db)]
```

- **FastAPI** exposes the REST endpoints and validates requests and responses.
- **SQLModel** defines each table once. The same class is used as the database table and as the Pydantic model for request and response bodies.
- **SQLite** stores the data in a single file, `backend/MountainHut.db`, so no database server is needed.

### Tech stack

| Component         | Library                      | Version             |
| ----------------- | ---------------------------- | ------------------- |
| Fronted Framework | React                        |                 |
| API framework     | FastAPI                      | 0.142.2             |
| ORM / models      | SQLModel (on SQLAlchemy 2.1) | 0.0.48              |
| Database          | SQLite                       | bundled with Python |
| Tests             | pytest + `unittest.mock`     | pytest 9.1.1        |

The requirements of the backend can be found in the [requirements.txt](../backend/requirements.txt) in the backend folder. To install and it is suggested to check the appropriate document in that folder with all the instructions.

### Backend structure

The backend code is in the [`backend/app/`](../backend/app/) package:

```
app/
├── main.py              # creates the app, startup logic (lifespan), mounts the routers
├── config.py            # settings read from environment variables (DATABASE_URL)
├── database.py          # engine, get_session / SessionDep dependency
├── models/              # SQLModel tables and request bodies
│   #all the models here
├── routers/             # HTTP endpoints, one APIRouter per resource
│   # all the routers
└── services/            # logic shared by the routes
  
```

### Database

This schema shows the database of `dev`. Later user stories may change it.

```mermaid
erDiagram
    USER ||--o{ SLOT : "creates"
    USER ||--o{ BOOKING : "makes"
    SLOT ||--o{ BOOKING : "receives"
    SLOT ||--o{ SLOT_TABLE : "offers"
    TABLE ||--o{ SLOT_TABLE : "is offered in"
    BOOKING ||--o{ BOOKING_TABLE : "uses"
    SLOT_TABLE ||--o{ BOOKING_TABLE : "is used by"
    BOOKING ||--o{ BOOKING_REQUIREMENT : "has"
    USER ||--o{ PWD_RESET : "asks for"
    MENU |o--o{ SLOT : "is served in"
    USER |o--o{ HIKE : "registers"
    HIKE ||--o{ HIKE_POINT : "goes through"
    POINT ||--o{ HIKE_POINT : "is part of"
    HIKE ||--o{ PARTY_MEMBER : "has"
    HIKE ||--o{ NOTIFICATION : "raises"

    USER {
        int id PK
        string username
        string name
        string surname
        string email UK
        string mobile_number
        string notes
        string emergency_contact
        string password_hash
        string role
        bool must_change_password
        bool is_guest
    }
    TABLE {
        int id PK
        int number UK
        int capacity
        string location
    }
    SLOT {
        int id PK
        datetime start_time
        datetime end_time
        int created_by FK
        int menu_id FK
    }
    MENU {
        int id PK
        string text_menu
        datetime created_at
        bool predefined
    }
    SLOT_TABLE {
        int id PK
        int slot_id FK
        int table_id FK
        int occupied_seats
    }
    BOOKING {
        int id PK
        int user_id FK
        int slot_id FK
        int party_size
        datetime created_at
    }
    BOOKING_TABLE {
        int id PK
        int booking_id FK
        int slot_table_id FK
        int seats_booked
    }
    BOOKING_REQUIREMENT {
        int id PK
        int booking_id FK
        bool allergies
        string description
    }
    PWD_RESET {
        int id PK
        int user_id FK
        string token_hash UK
        datetime expire_at
        bool used
    }
    HIKE {
        int id PK
        int hiker_id FK
        string name
        string destination_name
        string description
        datetime start_time
        datetime expected_arrival
        int duration_minutes
        bool arrived
        bool suggested
        int party_size
    }
    POINT {
        int id PK
        string name
        bool predefined
    }
    HIKE_POINT {
        int id PK
        int hike_id FK
        int point_id FK
    }
    PARTY_MEMBER {
        int id PK
        int hike_id FK
        string name
        string surname
        string phone_number
    }
    NOTIFICATION {
        int id PK
        int hike_id FK
        int missing_hours
        datetime created_at
        bool notified
    }
```

Columns are `NOT NULL` unless marked as nullable.

#### `user`

A person with an account in the system, or a guest added by the staff to put in a booking.

| Column                 | Type    | Constraints        | Description                               |
|------------------------|---------|--------------------|-------------------------------------------|
| `id`                   | INTEGER | PK                 | User identifier                           |
| `username`             | VARCHAR |                    | Username                                  |
| `name`                 | VARCHAR |                    | First name                                |
| `surname`              | VARCHAR |                    | Last name                                 |
| `email`                | VARCHAR | UNIQUE, nullable   | Email address. `NULL` for a guest         |
| `mobile_number`        | VARCHAR |                    | Mobile number                             |
| `notes`                | VARCHAR | nullable           | Free notes                                |
| `emergency_contact`    | VARCHAR | nullable           | Emergency contact                         |
| `password_hash`        | VARCHAR |                    | Password hash                             |
| `role`                 | VARCHAR |                    | `Hiker`, `Warden` or `Employee`           |
| `must_change_password` | BOOLEAN | default `0`        | `1` when the password was generated by [`POST /registerHiker`](#post-registerhiker) and has not been changed yet |
| `is_guest`             | BOOLEAN | default `0`        | `1` for a guest created by [`POST /registerGuest`](#post-registerguest), who can't log in |

Older databases get them at startup: `add_user_profile_columns` adds the two columns, and `make_user_email_nullable` rebuilds the table because SQLite can't change a column. Several guests can have a `NULL` email, since the unique index only applies to real emails.

#### `table`

A physical table of the hut.

| Column     | Type    | Constraints | Description          |
|------------|---------|-------------|----------------------|
| `id`       | INTEGER | PK          | Table identifier     |
| `number`   | INTEGER | UNIQUE      | Number of the table  |
| `capacity` | INTEGER | CHECK `> 0` | Total seats          |
| `location` | VARCHAR |             | Where the table is   |

#### `menu`

A menu text that can be stored independently and assigned to one or more slots.

| Column       | Type     | Constraints | Description                        |
|--------------|----------|-------------|------------------------------------|
| `id`         | INTEGER  | PK          | Menu identifier                    |
| `text_menu`  | VARCHAR  |             | Markdown menu text                 |
| `created_at` | DATETIME |             | Creation time                      |
| `predefined` | BOOLEAN  |             | Whether the menu appears in the reusable preset list |

#### `slot`

A time window that can be booked.

| Column       | Type     | Constraints    | Description               |
|--------------|----------|----------------|---------------------------|
| `id`         | INTEGER  | PK             | Slot identifier           |
| `start_time` | DATETIME |                | Start of the slot         |
| `end_time`   | DATETIME |                | End of the slot           |
| `created_by` | INTEGER  | FK → [`user.id`](#user) | User who defined the slot |
| `menu_id`    | INTEGER  | FK → [`menu.id`](#menu), nullable | Menu assigned to the slot |

#### `slot_table`

A table available in a slot. A slot offers one or more tables.

| Column           | Type    | Constraints     | Description                    |
|------------------|---------|-----------------|--------------------------------|
| `id`             | INTEGER | PK              | Identifier a booking refers to |
| `slot_id`        | INTEGER | FK → [`slot.id`](#slot)  | The slot                       |
| `table_id`       | INTEGER | FK → [`table.id`](#table) | The table offered              |
| `occupied_seats` | INTEGER | CHECK `>= 0`    | Seats already taken            |

Each table appears at most once per slot: `UNIQUE (slot_id, table_id)`.
The `occupied_seats` is redundant on porpuse to not recaulcate it every time from the bookings table.
#### `booking`

A reservation made by a user for a slot.

| Column       | Type     | Constraints    | Description               |
|--------------|----------|----------------|---------------------------|
| `id`         | INTEGER  | PK             | Booking identifier        |
| `user_id`    | INTEGER  | FK → [`user.id`](#user) | User who made the booking |
| `slot_id`    | INTEGER  | FK → [`slot.id`](#slot) | The booked slot           |
| `party_size` | INTEGER  | CHECK `> 0`    | Number of people          |
| `created_at` | DATETIME |                | Creation time             |

#### `booking_table`

The seats a booking uses on one of the tables of its slot. A booking uses one or more of them.

| Column          | Type    | Constraints          | Description              |
|-----------------|---------|----------------------|--------------------------|
| `id`            | INTEGER | PK                   | Identifier               |
| `booking_id`    | INTEGER | FK → [`booking.id`](#booking)    | The booking              |
| `slot_table_id` | INTEGER | FK → [`slot_table.id`](#slot_table) | The table in the slot    |
| `seats_booked`  | INTEGER | CHECK `> 0`          | Seats used on that table |

Each slot table appears at most once per booking: `UNIQUE (booking_id, slot_table_id)`.

#### `booking_requirement`

A need of the party of a booking, such as an allergy. A booking has zero or more of them. Defined in [`models/booking_requirement.py`](../backend/app/models/booking_requirement.py).

| Column        | Type    | Constraints                   | Description                         |
|---------------|---------|-------------------------------|-------------------------------------|
| `id`          | INTEGER | PK                            | Identifier                          |
| `booking_id`  | INTEGER | FK → [`booking.id`](#booking) | The booking                         |
| `allergies`   | BOOLEAN | default `0`                   | `1` if the need is about an allergy |
| `description` | VARCHAR | nullable                      | Free text                           |

The rows are written from the `requirements` of [`POST /booking`](#post-booking), [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id), [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id) and [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id), and read by [`GET /booking`](#get-booking), [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id) and the emails. A `PATCH` that sends `requirements` deletes all the rows of the booking and writes the new ones. [`DELETE /booking/{booking_id}`](#delete-bookingbooking_id) deletes them with the booking.

#### `pwd_reset`

A password reset link sent by [`POST /auth/forgot-password`](#post-authforgot-password). Defined in [`models/user.py`](../backend/app/models/user.py).

| Column       | Type     | Constraints                 | Description                                        |
|--------------|----------|-----------------------------|----------------------------------------------------|
| `id`         | INTEGER  | PK                          | Identifier                                         |
| `user_id`    | INTEGER  | FK → [`user.id`](#user)     | The user who asked for the reset                   |
| `token_hash` | VARCHAR  | UNIQUE, indexed             | SHA-256 hash of the token in the link              |
| `expire_at`  | DATETIME |                             | When the link stops working, in UTC                |
| `used`       | BOOLEAN  | default `0`                 | `1` once the link can no longer be used            |

Only the hash of the token is saved: the token itself is only in the email, so someone reading the database can't reset a password. [`POST /auth/reset-password`](#post-authreset-password) hashes the token it receives to find the row.

A row is never deleted. `used` becomes `1` when:

- the link is used by [`POST /auth/reset-password`](#post-authreset-password). All the other pending links of the user are marked as used too.
- the user changes the password with [`POST /auth/change-password`](#post-authchange-password)

An expired row keeps `used = 0`, but it is refused because of `expire_at`. SQLite returns `expire_at` without its time zone, so the code reads it as UTC.

#### `hike`

Either a hike registered by a hiker, or a popular hike suggested by the staff (`suggested = 1`). This table and the four below are defined in [`models/hike.py`](../backend/app/models/hike.py).

| Column             | Type     | Constraints                       | Description                                       |
|--------------------|----------|-----------------------------------|---------------------------------------------------|
| `id`               | INTEGER  | PK                                | Hike identifier                                   |
| `hiker_id`         | INTEGER  | FK → [`user.id`](#user), nullable | The hiker. `NULL` for a popular hike              |
| `name`             | VARCHAR  |                                   | Name of the hike                                  |
| `destination_name` | VARCHAR  |                                   | Where the hike goes                               |
| `description`      | VARCHAR  | nullable                          | Free text                                         |
| `start_time`       | DATETIME | nullable                          | Departure. `NULL` for a popular hike              |
| `expected_arrival` | DATETIME | nullable, CHECK `> start_time`    | Expected arrival. `NULL` for a popular hike       |
| `duration_minutes` | INTEGER  | nullable, CHECK `> 0`             | Average duration of a popular hike                |
| `arrived`          | BOOLEAN  |                                   | `1` once the hiker has confirmed the safe arrival |
| `suggested`        | BOOLEAN  |                                   | `1` for a popular hike                            |
| `party_size`       | INTEGER  | nullable, CHECK `> 0`             | Number of people, if known                        |

#### `point`

A place a hike can go through.

| Column       | Type    | Constraints | Description                                                                 |
|--------------|---------|-------------|-----------------------------------------------------------------------------|
| `id`         | INTEGER | PK          | Point identifier                                                            |
| `name`       | VARCHAR |             | Name of the point                                                           |
| `predefined` | BOOLEAN |             | `1` for a point of interest added by the staff, `0` for a hiker's own point |

#### `hike_point`

A point a hike goes through. The order of the `id` is the order of the route.

| Column     | Type    | Constraints               | Description |
|------------|---------|---------------------------|-------------|
| `id`       | INTEGER | PK                        | Identifier  |
| `hike_id`  | INTEGER | FK → [`hike.id`](#hike)   | The hike    |
| `point_id` | INTEGER | FK → [`point.id`](#point) | The point   |

Each point appears at most once per hike: `UNIQUE (hike_id, point_id)`.

#### `party_member`

A person hiking with the hiker who registered the hike.

| Column         | Type    | Constraints             | Description  |
|----------------|---------|-------------------------|--------------|
| `id`           | INTEGER | PK                      | Identifier   |
| `hike_id`      | INTEGER | FK → [`hike.id`](#hike) | The hike     |
| `name`         | VARCHAR |                         | First name   |
| `surname`      | VARCHAR |                         | Last name    |
| `phone_number` | VARCHAR | nullable                | Phone number |

#### `notification`

An alert for a hike whose hiker has not arrived: one per hike and per hour of delay. See **How overdue hikes are found** in [`GET /hike/overdue`](#get-hikeoverdue).

| Column          | Type     | Constraints               | Description                                   |
|-----------------|----------|---------------------------|-----------------------------------------------|
| `id`            | INTEGER  | PK                        | Identifier                                    |
| `hike_id`       | INTEGER  | FK → [`hike.id`](#hike)   | The late hike                                 |
| `missing_hours` | INTEGER  | CHECK between `2` and `6` | Hours of delay                                |
| `created_at`    | DATETIME |                           | Creation time                                 |
| `notified`      | BOOLEAN  |                           | `1` once the staff has acknowledged the alert |

Each delay appears at most once per hike: `UNIQUE (hike_id, missing_hours)`.



## Backend EndPoint
The full OpenAPI documentation can be found on the backend URL at [`/docs`](http://127.0.0.1:8000/docs), which is autogenerated by the FastAPI framework. The links to `127.0.0.1:8000` work while the backend is running locally.

### Authentication

A login gives the client a signed token (JWT). The code is in [`services/auth.py`](../backend/app/services/auth.py). Each request that needs a login must carry the token in one of two ways:

| Way            | Sent as                         | Obtained from                                                                 |
|----------------|---------------------------------|-------------------------------------------------------------------------------|
| Session cookie | `session` cookie                | [`POST /login`](#post-login) or [`POST /token`](#post-token), which both set it |
| Bearer token   | `Authorization: Bearer <token>` | The `access_token` returned by [`POST /token`](#post-token)                   |

If a request carries both, only the cookie is checked. A request with an invalid cookie is refused even if its Bearer token is valid.

The cookie is HTTP-only with `SameSite=Lax`, so page scripts can't read it. It is sent only over HTTPS when `SESSION_COOKIE_SECURE=true`.

The token is signed with `SECRET_KEY` (HS256) and contains:

| Claim      | Content                                        |
|------------|------------------------------------------------|
| `sub`      | The [`user`](#user) `id`, as a string          |
| `username` | The username                                   |
| `role`     | `Hiker`, `Warden` or `Employee`                |
| `must_change_password` | `true` if the user must change the password before using the other routes |
| `exp`      | Expiry, 30 minutes after the login by default (`ACCESS_TOKEN_EXPIRE_MINUTES`) |

The server keeps no list of sessions and trusts the content of a signed token until it expires. This means that:

- a token stays valid after [`POST /logout`](#post-logout), which only removes the cookie
- a token keeps the role it was created with, even if the user's role changes
- a token stays valid if its user is deleted, unless the route checks the database as [`POST /booking`](#post-booking) does

Routes limited to some roles use the `require_role` dependency, which answers `403` to any other role.

**Forced password change**: a hiker created by the staff with [`POST /registerHiker`](#post-registerhiker) gets a password by email and has `must_change_password` set. Until the password is changed, `require_role` answers `403 Password change required` on every route that uses it. Only the routes that don't use `require_role` still work: [`GET /users/me`](#get-usersme), [`POST /auth/change-password`](#post-authchange-password), [`POST /logout`](#post-logout) and the public routes. [`POST /auth/change-password`](#post-authchange-password) clears the flag and sets a new `session` cookie, so the user can go on without logging in again. A client that uses the Bearer token must log in again to get a token without the flag.

Passwords are stored as Argon2 hashes in `password_hash`, never in clear text.

### Routes

All the routes of the backend, defined in [`routers/slot.py`](../backend/app/routers/slot.py), [`routers/menu.py`](../backend/app/routers/menu.py), [`routers/booking.py`](../backend/app/routers/booking.py), [`routers/availability.py`](../backend/app/routers/availability.py), [`routers/auth.py`](../backend/app/routers/auth.py), [`routers/tables.py`](../backend/app/routers/tables.py), [`routers/user.py`](../backend/app/routers/user.py), [`routers/hike.py`](../backend/app/routers/hike.py) and [`routers/point.py`](../backend/app/routers/point.py). Click a route for its details, or its errors for the list of errors it can return.

The table describes `dev`. These routes are not on `main` yet: [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id), [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id), [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables), [`PUT /hike/{hike_id}/party`](#put-hikehike_idparty), [`GET /hike/overdue`](#get-hikeoverdue) and [`POST /hike/{hike_id}/overdue/ack`](#post-hikehike_idoverdueack).

| Method | Route                                                            | Login required              | Input                                                                                         | Success                                                                 | Errors                                                                            |
|--------|------------------------------------------------------------------|-----------------------------|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| GET    | [`/slot`](#get-slot)                                             | No                          | -                                                                                             | `200` list of [`SlotAvailability`](#slotavailability-object)            | None                                                                              |
| GET    | [`/slot/{id}`](#get-slotid)                                      | No                          | `id` in the path (int)                                                                        | `200` [`SlotDetail`](#slotdetail-object)                                | [`404`, `422`](#get-slotid-errors)                                                |
| GET    | [`/availability`](#get-availability)                             | No                          | Query: `date`, `time`, `party_size`                                                           | `200` [`AvailabilityResponse`](#availabilityresponse-object)            | [`400`, `422`](#get-availability-errors)                                          |
| POST   | [`/booking`](#post-booking)                                      | Yes, `Hiker` only           | [`BookingCreate`](#bookingcreate-object) body                                                 | `201` [`BookingResponse`](#bookingresponse-object)                      | [`400`, `401`, `403`, `409`, `422`](#post-booking-errors)                         |
| GET    | [`/booking`](#get-booking)                                       | Yes, `Hiker` only           | -                                                                                             | `200` list of [`BookingDetails`](#bookingdetails-object)                | [`401`, `403`](#get-booking-errors)                                               |
| PATCH  | [`/booking/{booking_id}`](#patch-bookingbooking_id)              | Yes, `Hiker` only           | `booking_id` in the path, [`BookingUpdate`](#bookingupdate-object) body                       | `200` [`BookingResponse`](#bookingresponse-object)                      | [`400`, `401`, `403`, `404`, `409`, `422`](#patch-bookingbooking_id-errors)       |
| DELETE | [`/booking/{booking_id}`](#delete-bookingbooking_id)             | Yes, `Hiker` only           | `booking_id` in the path (int)                                                                | `204` with no body                                                      | [`401`, `403`, `404`, `422`](#delete-bookingbooking_id-errors)                    |
| POST   | [`/booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id)        | Yes, `Employee` or `Warden` | `hiker_id` in the path, [`BookingCreate`](#bookingcreate-object) body                         | `201` [`BookingResponse`](#bookingresponse-object)                      | [`400`, `401`, `403`, `404`, `409`, `422`](#post-bookinghikerhiker_id-errors)     |
| GET    | [`/booking/slot/{slot_id}`](#get-bookingslotslot_id)             | Yes, `Employee` or `Warden` | `slot_id` in the path (int)                                                                   | `200` list of [`SlotBooking`](#slotbooking-object)                      | [`401`, `403`, `404`, `422`](#get-bookingslotslot_id-errors)                      |
| PATCH  | [`/booking/staff/{booking_id}`](#patch-bookingstaffbooking_id)   | Yes, `Employee` or `Warden` | `booking_id` in the path, [`BookingUpdate`](#bookingupdate-object) body                       | `200` [`BookingResponse`](#bookingresponse-object)                      | [`400`, `401`, `403`, `404`, `409`, `422`](#patch-bookingstaffbooking_id-errors)  |
| PATCH  | [`/booking/{booking_id}/tables`](#patch-bookingbooking_idtables) | Yes, `Employee` or `Warden` | `booking_id` in the path, [`BookingTableReassignment`](#bookingtablereassignment-object) body | `200` [`BookingResponse`](#bookingresponse-object)                      | [`400`, `401`, `403`, `404`, `409`, `422`](#patch-bookingbooking_idtables-errors) |
| POST   | [`/register`](#post-register)                                    | No                          | [`RegisterRequest`](#registerrequest-object) body                                             | `201` [`UserPublic`](#userpublic-object)                                | [`409`, `422`](#post-register-errors)                                             |
| POST   | [`/login`](#post-login)                                          | No                          | [`LoginRequest`](#loginrequest-object) body                                                   | `200` [`UserPublic`](#userpublic-object) and the `session` cookie       | [`401`, `422`](#post-login-errors)                                                |
| POST   | [`/token`](#post-token)                                          | No                          | Form data: `username` (the email), `password`                                                 | `200` [`TokenResponse`](#tokenresponse-object) and the `session` cookie | [`401`, `422`](#post-token-errors)                                                |
| POST   | [`/logout`](#post-logout)                                        | No                          | -                                                                                             | `204` with no body                                                      | None                                                                              |
| GET    | [`/users/me`](#get-usersme)                                      | Yes, any role               | -                                                                                             | `200` [`UserPublic`](#userpublic-object)                                | [`401`](#get-usersme-errors)                                                      |
| POST   | [`/auth/forgot-password`](#post-authforgot-password)             | No                          | Query: `user_email`                                                                           | `201` with a message                                                    | [`422`](#post-authforgot-password-errors)                                         |
| POST   | [`/auth/reset-password`](#post-authreset-password)               | No                          | [`ResetPasswordRequest`](#resetpasswordrequest-object) body                                   | `204` with no body                                                      | [`400`, `422`](#post-authreset-password-errors)                                   |
| POST   | [`/auth/change-password`](#post-authchange-password)             | Yes, any role               | [`ChangePasswordRequest`](#changepasswordrequest-object) body                                 | `204` with no body and a new `session` cookie                           | [`400`, `401`, `422`](#post-authchange-password-errors)                           |
| GET    | [`/profileCheck`](#get-profilecheck)                             | Yes, `Employee` or `Warden` | Query: `email`                                                                                | `200` [`UserBookingCreation`](#userbookingcreation-object)              | [`401`, `403`, `404`, `422`](#get-profilecheck-errors)                            |
| GET    | [`/hikers/search`](#get-hikerssearch)                            | Yes, `Employee` or `Warden` | Query: `q`, optional `limit`                                                                  | `200` list of [`HikerSearchResult`](#hikersearchresult-object)          | [`401`, `403`, `422`](#get-hikerssearch-errors)                                   |
| POST   | [`/registerHiker`](#post-registerhiker)                          | Yes, `Employee` or `Warden` | [`RegisterRequestEmployee`](#registerrequestemployee-object) body                             | `201` [`UserBookingCreation`](#userbookingcreation-object)              | [`401`, `403`, `409`, `422`](#post-registerhiker-errors)                          |
| POST   | [`/registerGuest`](#post-registerguest)                          | Yes, `Employee` or `Warden` | [`Guest`](#guest-object) body                                                                 | `201` [`UserBookingCreation`](#userbookingcreation-object)              | [`401`, `403`, `422`](#post-registerguest-errors)                                 |
| DELETE | [`/guests/{guest_id}`](#delete-guestsguest_id)                   | Yes, `Employee` or `Warden` | `guest_id` in the path (int)                                                                  | `204` with no body                                                      | [`401`, `403`, `404`, `409`, `422`](#delete-guestsguest_id-errors)                |
| GET    | [`/tables`](#get-tables)                                         | Yes, `Employee` or `Warden` | -                                                                                             | `200` list of [`Table`](#table-object)                                  | [`401`, `403`](#get-tables-errors)                                                |
| POST   | [`/tables`](#post-tables)                                        | Yes, `Employee` or `Warden` | [`TableCreate`](#tablecreate-object) body                                                     | `201` [`Table`](#table-object)                                          | [`401`, `403`, `409`, `422`](#post-tables-errors)                                 |
| GET    | [`/menus`](#get-menus)                                           | Yes, `Employee` or `Warden` | -                                                                                             | `200` list of [`PublicMenu`](#publicmenu-object)                        | [`401`, `403`](#get-menus-errors)                                                 |
| GET    | [`/menus/{id}`](#get-menusid)                                    | No                          | `id` in the path (int)                                                                        | `200` [`PublicMenu`](#publicmenu-object)                                | [`404`, `422`](#get-menusid-errors)                                               |
| POST   | [`/menus`](#post-menus)                                          | Yes, `Employee` or `Warden` | [`MenuCreate`](#menucreate-object) body                                                       | `201` [`PublicMenu`](#publicmenu-object)                                | [`401`, `403`, `422`](#post-menus-errors)                                         |
| PATCH  | [`/menus/{id}`](#patch-menusid)                                  | Yes, `Employee` or `Warden` | `id` in the path, [`MenuPatch`](#menupatch-object) body                                       | `200` [`PublicMenu`](#publicmenu-object)                                | [`401`, `403`, `404`, `409`, `422`](#patch-menusid-errors)                        |
| DELETE | [`/menus/{id}`](#delete-menusid)                                 | Yes, `Employee` or `Warden` | `id` in the path (int)                                                                        | `204` with no body                                                      | [`401`, `403`, `404`, `409`, `422`](#delete-menusid-errors)                       |
| GET    | [`/slots`](#get-slots)                                           | Yes, `Employee` or `Warden` | Optional query: `date`, `from_date`, `to_date`                                                | `200` list of [`SlotListItem`](#slotlistitem-object)                    | [`400`, `401`, `403`, `422`](#get-slots-errors)                                   |
| GET    | [`/slots/week`](#get-slotsweek)                                  | Yes, `Employee` or `Warden` | Query: `date`                                                                                 | `200` list of [`Slot`](#slot-object)                                    | [`401`, `403`, `422`](#get-slotsweek-errors)                                      |
| GET    | [`/slots/{id}`](#get-slotsid)                                    | Yes, `Employee` or `Warden` | `id` in the path (int)                                                                        | `200` [`SlotDetail`](#slotdetail-object)                                | [`401`, `403`, `404`, `422`](#get-slotsid-errors)                                 |
| POST   | [`/slots`](#post-slots)                                          | Yes, `Employee` or `Warden` | [`SlotCreate`](#slotcreate-object) body                                                       | `201` [`Slot`](#slot-object)                                            | [`401`, `403`, `409`, `422`](#post-slots-errors)                                  |
| POST   | [`/slots/{id}/tables`](#post-slotsidtables)                      | Yes, `Employee` or `Warden` | `id` in the path, [`SlotTablesAdd`](#slottablesadd-object) body                               | `200` [`SlotDetail`](#slotdetail-object)                                | [`400`, `401`, `403`, `404`, `409`, `422`](#post-slotsidtables-errors)            |
| POST   | [`/slots/{id}/copy`](#post-slotsidcopy)                          | Yes, `Employee` or `Warden` | `id` in the path, [`CopySlotRequest`](#copyslotrequest-object) body                           | `200` [`SlotDetail`](#slotdetail-object)                                | [`400`, `401`, `403`, `404`, `409`, `422`](#post-slotsidcopy-errors)              |
| POST   | [`/slots/week/copy`](#post-slotsweekcopy)                        | Yes, `Employee` or `Warden` | [`CopyWeekScheduleRequest`](#copyweekschedulerequest-object) body                             | `201` list of [`Slot`](#slot-object)                                    | [`400`, `401`, `403`, `409`, `422`](#post-slotsweekcopy-errors)                   |
| PUT    | [`/slots/{id}/menu`](#put-slotsidmenu)                           | Yes, `Employee` or `Warden` | `id` in the path, [`SlotMenuUpdate`](#slotmenuupdate-object) body                             | `200` [`PublicMenu`](#publicmenu-object)                                | [`400`, `401`, `403`, `404`, `422`](#put-slotsidmenu-errors)                      |
| DELETE | [`/slots/{id}/menu`](#delete-slotsidmenu)                        | Yes, `Employee` or `Warden` | `id` in the path (int)                                                                        | `204` with no body                                                      | [`400`, `401`, `403`, `404`, `422`](#delete-slotsidmenu-errors)                   |
| POST   | [`/hike`](#post-hike)                                            | Yes, `Hiker` only           | [`HikeCreate`](#hikecreate-object) body                                                       | `201` [`HikePublic`](#hikepublic-object)                                | [`401`, `403`, `404`, `409`, `422`](#post-hike-errors)                            |
| GET    | [`/hike/mine`](#get-hikemine)                                    | Yes, `Hiker` only           | -                                                                                             | `200` list of [`HikePublic`](#hikepublic-object)                        | [`401`, `403`](#get-hikemine-errors)                                              |
| PUT    | [`/hike/{hike_id}/party`](#put-hikehike_idparty)                 | Yes, `Hiker` only           | `hike_id` in the path, [`PartyDetails`](#partydetails-object) body                            | `200` [`HikePublic`](#hikepublic-object)                                | [`401`, `403`, `404`, `409`, `422`](#put-hikehike_idparty-errors)                 |
| POST   | [`/hike/{hike_id}/safeArrival`](#post-hikehike_idsafearrival)    | Yes, `Hiker` only           | `hike_id` in the path (int)                                                                   | `200` [`HikePublic`](#hikepublic-object)                                | [`401`, `403`, `404`, `422`](#post-hikehike_idsafearrival-errors)                 |
| GET    | [`/hike/popular`](#get-hikepopular)                              | Yes, any role               | -                                                                                             | `200` list of [`PopularHikePublic`](#popularhikepublic-object)          | [`401`](#get-hikepopular-errors)                                                  |
| POST   | [`/hike/popular`](#post-hikepopular)                             | Yes, `Employee` or `Warden` | [`PopularHikeCreate`](#popularhikecreate-object) body                                         | `201` [`PopularHikePublic`](#popularhikepublic-object)                  | [`401`, `403`, `404`, `409`, `422`](#post-hikepopular-errors)                     |
| POST   | [`/hike/popular/copy`](#post-hikepopularcopy)                    | Yes, `Hiker` only           | [`HikeCopy`](#hikecopy-object) body                                                           | `201` [`HikePublic`](#hikepublic-object)                                | [`401`, `403`, `404`, `409`, `422`](#post-hikepopularcopy-errors)                 |
| GET    | [`/hike/active`](#get-hikeactive)                                | Yes, `Employee` or `Warden` | -                                                                                             | `200` list of [`ActiveHikePublic`](#activehikepublic-object)            | [`401`, `403`](#get-hikeactive-errors)                                            |
| GET    | [`/hike/overdue`](#get-hikeoverdue)                              | Yes, `Employee` or `Warden` | -                                                                                             | `200` list of [`OverdueHikePublic`](#overduehikepublic-object)          | [`401`, `403`](#get-hikeoverdue-errors)                                           |
| POST   | [`/hike/{hike_id}/overdue/ack`](#post-hikehike_idoverdueack)     | Yes, `Employee` or `Warden` | `hike_id` in the path (int)                                                                   | `204` with no body                                                      | [`401`, `403`, `404`, `422`](#post-hikehike_idoverdueack-errors)                  |
| GET    | [`/point`](#get-point)                                           | Yes, any role               | -                                                                                             | `200` list of [`PointPublic`](#pointpublic-object)                      | [`401`](#get-point-errors)                                                        |
| POST   | [`/point`](#post-point)                                          | Yes, `Employee` or `Warden` | [`PointCreate`](#pointcreate-object) body                                                     | `201` [`PointPublic`](#pointpublic-object)                              | [`401`, `403`, `409`, `422`](#post-point-errors)                                  |
| POST   | [`/point/custom`](#post-pointcustom)                             | Yes, `Hiker` only           | [`PointCreate`](#pointcreate-object) body                                                     | `201` [`PointPublic`](#pointpublic-object)                              | [`401`, `403`, `409`, `422`](#post-pointcustom-errors)                            |

The `/slot` routes are public and are used by the hikers to choose a slot. The `/slots` routes are for the hut staff and show every slot, also the full, closed or past ones.

**How a hiker books a table**

1. Call [`GET /slot`](#get-slot) to see the slots open for booking.
2. Optionally, call [`GET /availability`](#get-availability) to check that the party fits in the chosen slot and see which tables it would get. This doesn't need a login.
3. Log in with [`POST /login`](#post-login) or [`POST /token`](#post-token). See [Authentication](#authentication).
4. Call [`POST /booking`](#post-booking) with the `date` and `time` of the chosen slot.

**How the staff define a slot**

1. Log in as `Employee` or `Warden`.
2. Call [`GET /tables`](#get-tables) to get the `id` of the tables. Create any missing table with [`POST /tables`](#post-tables).
3. Create the slot with [`POST /slots`](#post-slots). The new slot has no tables yet.
4. Give the slot its tables, either by listing them with [`POST /slots/{id}/tables`](#post-slotsidtables) or by copying them from another slot with [`POST /slots/{id}/copy`](#post-slotsidcopy).
5. Assign or edit its menu with [`PUT /slots/{id}/menu`](#put-slotsidmenu). This is only allowed before the slot starts.
6. To repeat a complete week, call [`POST /slots/week/copy`](#post-slotsweekcopy) with dates in the source and first destination weeks, plus the number of consecutive destination weeks to generate.

A slot with no tables has no free seats, so it doesn't appear in [`GET /slot`](#get-slot) and hikers can't book it.

**How a hiker manages their bookings**

1. Log in as the `Hiker`.
2. Call [`GET /booking`](#get-booking) to see the bookings, with their `id`.
3. Change one with [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id), at least 48 hours before its slot, or cancel it with [`DELETE /booking/{booking_id}`](#delete-bookingbooking_id). Each change and cancellation is confirmed by email.

**How the staff book for a hiker**, for example after a phone call

1. Log in as `Employee` or `Warden`.
2. Look for the hiker's account with [`GET /profileCheck`](#get-profilecheck) and the hiker's email.
3. If there is none, create it: [`POST /registerHiker`](#post-registerhiker) makes an account and emails its password to the hiker, while [`POST /registerGuest`](#post-registerguest) adds a guest with no email and no login.
4. Book with [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id), using the `id` from step 2 or 3.

If the hiker doesn't remember the email, [`GET /hikers/search`](#get-hikerssearch) finds the account by name or phone number too.

**How the staff rearrange the bookings of a slot**

1. Log in as `Employee` or `Warden`.
2. Find the slot with [`GET /slots`](#get-slots) or [`GET /slots/week`](#get-slotsweek), and its bookings with [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id).
3. Change the slot, the party size or the requirements of a booking with [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id), or choose its tables with [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables). [`GET /slots/{id}`](#get-slotsid) shows the free seats of each table.

The hiker gets an email with what changed.

**How a hiker registers a hike**

1. Log in as the `Hiker`.
2. Follow a popular hike: choose it from [`GET /hike/popular`](#get-hikepopular) and send its `id` with the times to [`POST /hike/popular/copy`](#post-hikepopularcopy). Or create a new one with [`POST /hike`](#post-hike), with points from [`GET /point`](#get-point) or added with [`POST /point/custom`](#post-pointcustom).
3. Until the hike starts, give or correct the party with [`PUT /hike/{hike_id}/party`](#put-hikehike_idparty).
4. After the hike, confirm the arrival with [`POST /hike/{hike_id}/safeArrival`](#post-hikehike_idsafearrival). Otherwise the staff are alerted two hours after the expected arrival.

**How the staff follow the hikes**

1. Log in as `Employee` or `Warden`.
2. See who is on the mountain with [`GET /hike/active`](#get-hikeactive), and who is late with [`GET /hike/overdue`](#get-hikeoverdue).
3. Acknowledge an alert with [`POST /hike/{hike_id}/overdue/ack`](#post-hikehike_idoverdueack).

**How a user recovers a forgotten password**

1. Call [`POST /auth/forgot-password`](#post-authforgot-password) with the email. If it is registered, the user gets an email with a link to `<FRONTEND_URL>/reset-password?token=<token>`.
2. The frontend page reads the `token` from the link and sends it with the new password to [`POST /auth/reset-password`](#post-authreset-password), within 10 minutes (`PWD_RESET_EXPIRE_MINUTES`).
3. Log in with the new password.

A logged-in user who knows the current password uses [`POST /auth/change-password`](#post-authchange-password) instead.

The Postman collection [`MH_E2E_slots.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_slots.postman_collection.json) runs the whole procedure as the warden: it creates a slot with tables 1 to 6, then creates four outdoor tables, copies the slot into a second one and adds the outdoor tables to it.

#### `GET /slot`

Returns the slots open for booking as a list of [`SlotAvailability`](#slotavailability-object). A slot is left out of the list when:

- it has no free seats, or
- it starts less than two hours from now.

The sample data creates three slots a day (07:00-10:00, 12:00-14:00 and 19:00-23:00), from Monday to Sunday, for the week in which the database is created and the next one. Once those two weeks have passed, this route returns only the slots created by the staff. To get new sample slots, delete `backend/MountainHut.db` and restart the backend with `SEED_DATA=true`.

Try it: <http://127.0.0.1:8000/slot>

#### `GET /slot/{id}`

Returns one slot as a [`SlotDetail`](#slotdetail-object), with all the tables it offers. Unlike [`GET /slot`](#get-slot), it also returns slots that are full or closed. It can fail with a [`404` or a `422`](#get-slotid-errors).

Try it: <http://127.0.0.1:8000/slot/1>

#### `GET /availability`

Tells whether a party fits in a slot, without booking it, and answers `200` with an [`AvailabilityResponse`](#availabilityresponse-object). It doesn't need a login, so a visitor can check before registering.

It takes three query parameters, all required:

| Parameter    | Format       | Description                                                                  |
|--------------|--------------|------------------------------------------------------------------------------|
| `date`       | `YYYY-MM-DD` | Day of the slot, in the hut's local time (`Europe/Rome`)                     |
| `time`       | `HH:MM:SS`   | Start of the slot, in the hut's local time (`12:00` and `12:00:00` both work) |
| `party_size` | int          | Number of people, greater than `0`                                           |

The slot is found like in [`POST /booking`](#post-booking): `date` and `time` must match the start of a slot exactly, and the slot must start at least two hours from now. Otherwise the answer is a [`400`](#get-availability-errors).

The tables are chosen with the same rules as [`POST /booking`](#post-booking) (see **How tables are assigned** there), so `tables` holds the tables the party would get if it booked now:

- If the party fits, `available` is `true` and `tables` lists the seats on each table.
- If it doesn't fit, `available` is `false` and `tables` is empty. This is still a `200`, not a `409`. A slot with no tables never fits.

The check only reads the database and changes nothing:

- no seats are held, so another booking made in between can take them, and the following [`POST /booking`](#post-booking) can still get a `409` or other tables
- it doesn't know who is asking, so it doesn't check whether the hiker already has a booking for that slot

The logic is in `check_availability` in [`services/booking.py`](../backend/app/services/booking.py).

Try it: <http://127.0.0.1:8000/availability?date=2026-10-31&time=13:30:00&party_size=11> (use the `date` and `time` of a slot from [`GET /slot`](#get-slot))

The Postman collection [`MH_E2E_availability.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_availability.postman_collection.json) checks parties of different sizes, the refused requests, and that a booking gets the tables the check promised.

#### `POST /booking`

Books a slot for the logged-in hiker and assigns the party to one or more tables. The body is a [`BookingCreate`](#bookingcreate-object), and the answer is a `201` with a [`BookingResponse`](#bookingresponse-object).

The slot is found from `date` and `time`, which must match the start of a slot exactly, in the hut's local time (`Europe/Rome`).

The request is refused when:

- the user is not a logged-in `Hiker`
- the body is not valid
- no slot starts at that `date` and `time`
- the slot starts less than two hours from now
- the hiker already has a booking for that slot
- the slot does not have enough free seats for the party

The errors are listed in [`POST /booking` errors](#post-booking-errors), in the order they are checked.

The booking, its [`booking_table`](#booking_table) rows and the `occupied_seats` counters are saved in one transaction, so a refused booking changes nothing. On SQLite the transaction takes the write lock before reading the free seats, so two parties can't get the same seats.

**How tables are assigned**

Parties book seats, not whole tables, so two parties can share a table that has enough free seats. The tables are chosen in this order:

1. If one table can seat the whole party, use the one with the fewest free seats. On a tie, use the lowest table number.
2. Otherwise split the party over the fewest tables possible, then leave the fewest free seats unused on them. On a tie, use the lowest table numbers. The table with the most free seats is filled first.

For example, a party of 11 with tables 3 and 4 fully free (6 seats each) gets 6 seats on table 3 and 5 on table 4, as shown in [`BookingResponse`](#bookingresponse-object).

**How to try it**

Use a newly registered hiker, or a slot the sample hiker hasn't booked yet: each sample hiker already has four bookings in the second sample week, and booking one of those slots again gets a `409`. The Postman collection [`MH_E2E_booking.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_booking.postman_collection.json) runs the whole procedure.

After the commit, a confirmation email (`Booking confirmation <reference>`) is sent to the hiker in the background. If it can't be sent, the error is only logged and the booking stays.

#### `GET /booking`

Returns the bookings of the logged-in hiker as a list of [`BookingDetails`](#bookingdetails-object), each with its tables and requirements. Past bookings are included, and the list has no set order.

Only the hiker's own bookings are returned. A booking with no [`booking_table`](#booking_table) row would be left out, but every booking made through the API has at least one.

Try it: <http://127.0.0.1:8000/booking> (log in as a hiker first)

#### `PATCH /booking/{booking_id}`

Changes a booking of the logged-in hiker from a [`BookingUpdate`](#bookingupdate-object) and answers `200` with the updated [`BookingResponse`](#bookingresponse-object). All the fields of the body are optional:

- `date` and `time` move the booking to another slot. They must be sent together.
- `party_size` changes the number of people.
- `requirements` replaces all the requirements of the booking. `[]` removes them all, and leaving the field out (or `null`) keeps the current ones.

The request is refused when:

- the booking doesn't exist or belongs to another hiker (both get the same `404`)
- the booked slot starts in less than 48 hours
- only one of `date` and `time` is sent
- the new slot doesn't exist, starts in less than two hours or starts in less than 48 hours
- the hiker already has another booking in the new slot
- the slot doesn't have enough free seats for the party

The errors are listed in [`PATCH /booking/{booking_id}` errors](#patch-bookingbooking_id-errors), in the order they are checked.

The current seats are released before the new ones are assigned, with the rules of **How tables are assigned** in [`POST /booking`](#post-booking). The party can keep its own seats, but it may also get other tables, even when only the requirements change or the body is `{}`. Everything happens in one transaction, so a refused change keeps the booking as it was.

After the commit, a `Booking changed <reference>` email is sent with the new details. The Postman collection [`MH_E2E_change_booking.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_change_booking.postman_collection.json) tests this route.

#### `DELETE /booking/{booking_id}`

Cancels a booking of the logged-in hiker and answers `204` with no body. The seats go back to the slot, and the booking and its requirements are deleted. A booking that doesn't exist or belongs to another hiker gets a [`404`](#delete-bookingbooking_id-errors).

Unlike [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id), there is no 48 hour limit: a booking can be cancelled at any time, also after its slot.

After the commit, a `Booking cancelled <reference>` email is sent to the hiker.

#### `POST /booking/hiker/{hiker_id}`

Lets an `Employee` or a `Warden` book for a hiker, for example after a phone call. The body is a [`BookingCreate`](#bookingcreate-object) and the answer is a `201` with a [`BookingResponse`](#bookingresponse-object), like [`POST /booking`](#post-booking). The two routes share the same code, so the checks, the table assignment and the confirmation email are the same.

`hiker_id` is the `id` of a [`user`](#user) with the `Hiker` role, found with [`GET /profileCheck`](#get-profilecheck) or created with [`POST /registerHiker`](#post-registerhiker) or [`POST /registerGuest`](#post-registerguest). Any other id gets a [`404`](#post-bookinghikerhiker_id-errors). For a guest no email is sent, because a guest has no address.

The booking belongs to the hiker. The staff can change it afterwards with [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id) and [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables), but they can't cancel it, because [`DELETE /booking/{booking_id}`](#delete-bookingbooking_id) only accepts the hiker who owns the booking.

#### `GET /booking/slot/{slot_id}`

Returns all the bookings of a slot as a list of [`SlotBooking`](#slotbooking-object), ordered by `id`, so the staff can rearrange them. Each one has its hiker, tables and requirements. A slot without bookings gives an empty list, and an unknown slot a [`404`](#get-bookingslotslot_id-errors).

The `slot_table_id` of each table is the one to send to [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables).

#### `PATCH /booking/staff/{booking_id}`

Lets the staff change the booking of any hiker. The body is the same [`BookingUpdate`](#bookingupdate-object) as [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id), and the answer is a `200` with the updated [`BookingResponse`](#bookingresponse-object).

It works like the hiker's route, except that:

- it accepts the booking of any hiker, guests included
- there are no time limits: the 48 hour and two hour rules don't apply, and the current or the new slot can also be in the past

As in the hiker's route, the tables are assigned again at every change, even if the body is `{}`. To choose the tables, call [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables) after this route, not before.

**Email to the hiker**

After a change made with this route or with [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables), the hiker gets a `Your booking <reference> has been updated` email that lists what changed and the new details. Nothing is sent if the booking is the same as before, if the change is refused, or if the hiker is a guest without an email. The email is prepared by `BookingUpdateMiddleware` in [`services/booking_update_notifier.py`](../backend/app/services/booking_update_notifier.py), which compares the booking before and after the request.

The Postman collection [`MH_E2E_staff_change_booking.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_staff_change_booking.postman_collection.json) covers this route, [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id) and [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables).

#### `PATCH /booking/{booking_id}/tables`

Lets the staff choose the tables of a booking. The body is a [`BookingTableReassignment`](#bookingtablereassignment-object) with the complete new assignment, which replaces the old one, and the answer is a `200` with the updated [`BookingResponse`](#bookingresponse-object). The slot and the party size don't change.

The request is refused when:

- the booking doesn't exist
- the same table is listed twice
- the seats don't add up to the `party_size` of the booking
- a table doesn't exist or is not in the slot of the booking
- a table doesn't have enough free seats. The seats the booking already has on it count as free.

The errors are listed in [`PATCH /booking/{booking_id}/tables` errors](#patch-bookingbooking_idtables-errors), in the order they are checked. A refused request changes nothing. There is no time limit, and the hiker gets the email described in [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id).

#### `POST /register`

Creates a new account from a [`RegisterRequest`](#registerrequest-object) and answers `201` with a [`UserPublic`](#userpublic-object). It doesn't log the user in, so a [`POST /login`](#post-login) is needed afterwards.

The server sets these values itself:

- `role` is always `Hiker`. A `Warden` or `Employee` account can't be created with this route.
- `username` is `<name>.<surname>` in lowercase, so `Mario Verdi` becomes `mario.verdi`. Two people with the same name get the same username: only `email` and `id` are unique.
- `email` is saved in lowercase, so an address can't be registered twice with different capitals.
- Spaces around `name`, `surname`, `mobile_number`, `notes` and `emergency_contact` are removed.

If the email is already registered the answer is a [`409`](#post-register-errors).

#### `POST /login`

Logs a user in from a [`LoginRequest`](#loginrequest-object). The answer is a `200` with a [`UserPublic`](#userpublic-object), and the token is set as the `session` cookie. This is the route for the web client. The email is not case-sensitive.

An unknown email and a wrong password get the same [`401`](#post-login-errors), so the answer doesn't reveal which emails are registered.

The sample users in [Roles](#roles) can log in here.

#### `POST /token`

Does the same as [`POST /login`](#post-login), following the OAuth2 standard. It is the login behind the **Authorize** button of [`/docs`](http://127.0.0.1:8000/docs), and it is useful for clients that send the token as a Bearer header.

It differs from [`POST /login`](#post-login) in three ways:

- The body is form data (`application/x-www-form-urlencoded`), not JSON.
- The email goes in the field called `username`, because the OAuth2 form has no email field. The real `username` of the user doesn't work here.
- The answer is a [`TokenResponse`](#tokenresponse-object) instead of a [`UserPublic`](#userpublic-object).

It also sets the `session` cookie, like [`POST /login`](#post-login).

#### `POST /logout`

Removes the `session` cookie and answers `204` with no body. It doesn't need a login, so it can't fail.

It doesn't cancel the token: a client that kept a copy can use it as a Bearer token until it expires. See [Authentication](#authentication).

#### `GET /users/me`

Returns the logged-in user as a [`UserPublic`](#userpublic-object). Any role can call it, so the client can use it to check who is logged in. It answers a [`401`](#get-usersme-errors) if there is no valid token.

The answer is read from the token, not from the database, so it may be out of date. See [Authentication](#authentication). It also has `must_change_password`, and it keeps working while the password change is pending, so the frontend can send the user to the change-password page.

Try it: <http://127.0.0.1:8000/users/me> (log in first)

The Postman collection [`MH_E2E_auth.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_auth.postman_collection.json) runs register, login, logout and `GET /users/me` in order.

#### `POST /auth/forgot-password`

Starts a password reset. The email is sent as the query parameter `user_email`, for example `/auth/forgot-password?user_email=anna.rossi@mail.example`, not in a body. It doesn't need a login, and the email is not case-sensitive.

The answer is always a `201` with the same body, whether the email is registered or not, so it doesn't reveal which emails exist:

```json
{
  "detail": "If the email is registered, a reset link has been sent"
}
```

If the email is registered:

1. A random token is created. Only its SHA-256 hash is saved, in the `pwd_reset` table, with an expiry 10 minutes later (`PWD_RESET_EXPIRE_MINUTES`).
2. After the commit, a `Password reset` email with the link `<FRONTEND_URL>/reset-password?token=<token>` is sent in the background. If it can't be sent, the error is only logged.

Asking again creates a new link, and the older links keep working until one of them is used or they expire.

#### `POST /auth/reset-password`

Sets a new password from the token of the reset email, sent in a [`ResetPasswordRequest`](#resetpasswordrequest-object), and answers `204` with no body. It doesn't need a login and it doesn't log the user in.

An unknown, used or expired token gets the same [`400`](#post-authreset-password-errors), so the user has to ask for a new link. When the reset works:

- every other pending link of the user stops working too
- `must_change_password` is cleared, because the user chose the password

#### `POST /auth/change-password`

Changes the password of the logged-in user from a [`ChangePasswordRequest`](#changepasswordrequest-object) and answers `204` with no body. Any role can call it.

`current_password` must be right, or the answer is a [`400`](#post-authchange-password-errors). This stops someone from changing the password on a session left open. The new password is not compared with the old one, so it can be the same.

When it works, every pending reset link of the user stops working. It also:

- clears `must_change_password`
- sets a new `session` cookie without the flag, so the other routes work right away (see [Authentication](#authentication))

#### `GET /profileCheck`

Lets the staff check whether a hiker has an account, from the query parameter `email`, for example `/profileCheck?email=anna.rossi@mail.example`. The answer is a `200` with a [`UserBookingCreation`](#userbookingcreation-object), whose `id` is the one to use in [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id).

The email is trimmed and lowercased first. Only users with the `Hiker` role are found: a staff email gets a [`404`](#get-profilecheck-errors) like an unknown one. Guests are never found, because they have no email.

#### `GET /hikers/search`

Lets the staff find hikers with an account while typing. The answer is a `200` with a list of [`HikerSearchResult`](#hikersearchresult-object), ordered by surname and name, and an empty list if nobody matches. Guests and staff are never found.

| Parameter | Required | Description                                                                |
|-----------|----------|----------------------------------------------------------------------------|
| `q`       | Yes      | Text to look for, from 1 to 100 characters. Only spaces give an empty list |
| `limit`   | No       | Maximum number of results, from `1` to `50`. Default `20`                  |

`q` can be any part of the name, the surname, the two together in either order, the email or the mobile number, and is not case-sensitive. A `q` written like a phone number is also compared by its digits only, so `3333456789` finds `+39 333 345 6789`.

Unlike [`GET /profileCheck`](#get-profilecheck), which needs the exact email, it accepts partial text. The `id` of a result is the one to use in [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id).

#### `POST /registerHiker`

Lets the staff create an account for a hiker from a [`RegisterRequestEmployee`](#registerrequestemployee-object), and answers `201` with a [`UserBookingCreation`](#userbookingcreation-object). It works like [`POST /register`](#post-register) (same `username`, lowercase email, trimmed fields, `409` for an email already used), except for the password:

- the server generates a random password and saves only its hash
- after the commit, a `Your Mountain Hut account` email with the account details, the password and the login link (`<FRONTEND_URL>/login`) is sent to the hiker. If it can't be sent, the error is only logged and the account stays.
- `must_change_password` is set, so the hiker must change the password at the first login (see [Authentication](#authentication))

#### `POST /registerGuest`

Lets the staff add a hiker who has no account, only to put them in a booking. The body is a [`Guest`](#guest-object), and the answer is a `201` with a [`UserBookingCreation`](#userbookingcreation-object) that has `email: null` and `is_guest: true`.

The guest is saved as a [`user`](#user) with the `Hiker` role, no email and `is_guest` set. Their `password_hash` holds the hash of a random password that is never shown, so nobody can log in as the guest. No email is sent.

Each call creates a new guest: the server doesn't check whether the same person was already added.

#### `DELETE /guests/{guest_id}`

Lets the staff remove a guest created with [`POST /registerGuest`](#post-registerguest), and answers `204` with no body. Only guests can be removed: an id that is not a guest gets a [`404`](#delete-guestsguest_id-errors), so hikers with an account and staff are never touched.

A guest who still has bookings gets a [`409`](#delete-guestsguest_id-errors). No route can cancel a guest's booking at the moment, because [`DELETE /booking/{booking_id}`](#delete-bookingbooking_id) only accepts the hiker who owns the booking, and a guest can't log in. So a guest with bookings can't be removed through the API.

#### `GET /tables`

Returns all the tables of the hut as a list of [`Table`](#table-object), ordered by `number`.

Try it: <http://127.0.0.1:8000/tables> (log in as staff first)

#### `POST /tables`

Creates a table of the hut from a [`TableCreate`](#tablecreate-object) and answers `201` with the new [`Table`](#table-object). The `id` is chosen by the database.

The `number` must not be used by another table, or the answer is a [`409`](#post-tables-errors). The new table is not added to any slot: use [`POST /slots/{id}/tables`](#post-slotsidtables) for that.

#### `GET /menus`

Returns the predefined menus as a list of [`PublicMenu`](#publicmenu-object), newest first. Each result includes `is_editable`, calculated from whether any slot references that menu. Requires an employee or warden login.

#### `GET /menus/{id}`

Returns one [`PublicMenu`](#publicmenu-object), whether or not it is predefined or assigned to a slot. The `is_editable` response field is calculated from its current slot associations. This route is public.

#### `POST /menus`

Creates a menu without associating it with a slot. The body is a [`MenuCreate`](#menucreate-object); the response is `201` with the created [`PublicMenu`](#publicmenu-object). The new menu has `is_editable: true`. Set `predefined` to `true` to include it in [`GET /menus`](#get-menus).

#### `PATCH /menus/{id}`

Updates only the fields supplied in the [`MenuPatch`](#menupatch-object) body (`text_menu`, `predefined`). This route is allowed only while the menu is not associated with any slot. A linked menu must be changed through [`PUT /slots/{id}/menu`](#put-slotsidmenu), which applies a slot-specific copy-on-write when the text changes.

The response is `200` with the updated [`PublicMenu`](#publicmenu-object), whose `is_editable` remains `true`. It returns `404` if the menu does not exist, `409` if it is assigned to any slot, and `422` for an empty patch or invalid field.

#### `DELETE /menus/{id}`

Deletes a menu only if it is not associated with any slot. It returns `204` with no body, `404` if the menu does not exist, or `409` if any slot refers to it.

#### `GET /slots`

Returns the slots as a list of [`SlotListItem`](#slotlistitem-object), ordered by `start_time`. Unlike [`GET /slot`](#get-slot), it also returns slots that are full, closed, in the past or without tables.

The list can be filtered with these query parameters, all optional and in the `YYYY-MM-DD` format:

| Parameter   | Keeps the slots that start          |
|-------------|-------------------------------------|
| `date`      | on that day                         |
| `from_date` | on that day or later                |
| `to_date`   | on that day or earlier              |

The day of a slot is the day it starts in the hut's local time (`Europe/Rome`). The parameters can be combined, for example `?from_date=2026-11-01&to_date=2026-11-08` for one week. If `from_date` is after `to_date` the answer is a [`400`](#get-slots-errors), and a date that is not valid gets a [`422`](#get-slots-errors).

Try it: <http://127.0.0.1:8000/slots> (log in as staff first)

#### `GET /slots/week`

Returns the slots of one week as a list of [`Slot`](#slot-object), ordered by `start_time`. The query parameter `date` (`YYYY-MM-DD`, required) can be any day of the week, which runs from Monday to Sunday in the hut's local time. A week without slots gives an empty list.

Try it: <http://127.0.0.1:8000/slots/week?date=2026-11-04> (log in as staff first)

#### `GET /slots/{id}`

Returns one slot as a [`SlotDetail`](#slotdetail-object), with all its tables. It gives the same answer as [`GET /slot/{id}`](#get-slotid) but needs a staff login. It can fail with a [`404`](#get-slotsid-errors) if there is no slot with that id.

#### `POST /slots`

Creates a slot from a [`SlotCreate`](#slotcreate-object) and answers `201` with the new [`Slot`](#slot-object). The server sets `created_by` to the logged-in user.

Send `start_time` and `end_time` with their UTC offset, as in the example of [`SlotCreate`](#slotcreate-object), so they are read in the hut's local time. `end_time` must be after `start_time`, or the answer is a [`422`](#post-slots-errors).

The slot must not overlap another slot, or the answer is a [`409`](#post-slots-errors). A slot can start exactly when another one ends. The server does not check that the slot is in the future.

The new slot has no tables. Add them with [`POST /slots/{id}/tables`](#post-slotsidtables) or [`POST /slots/{id}/copy`](#post-slotsidcopy).

#### `PUT /slots/{id}/menu`

Assigns a menu to the slot or replaces its current menu. Only employees and wardens can call this route, and the slot must not have started.

The [`SlotMenuUpdate`](#slotmenuupdate-object) body must contain at least one of `source_menu_id` or `text_menu`:

- `source_menu_id` alone reuses the existing menu row for this slot; multiple slots can refer to that row;
- `text_menu` creates a new menu with the supplied text;
- if both are provided with text different from the source, a new menu row is created with that text; if the text is unchanged, the existing source row is reused;
- `predefined` marks a newly created menu as reusable in [`GET /menus`](#get-menus). It does not change an existing source menu.

The source menu is never modified. If a slot that shares a menu is later updated with different text, the route creates a new row for that slot only (copy-on-write), leaving other slots unchanged. If the resolved text is already assigned to the slot, the current row is returned without creating a duplicate. The response is `200` with the assigned [`PublicMenu`](#publicmenu-object).

The request is rejected if the slot has started or is in the past, or if the body contains neither `source_menu_id` nor `text_menu`, a blank menu text, or text longer than 2,000 characters. See [`PUT /slots/{id}/menu` errors](#put-slotsidmenu-errors).

#### `DELETE /slots/{id}/menu`

Removes the menu association from this slot without deleting the menu record. The route checks that this specific slot has not started; associations of the same menu to other slots are left unchanged. If the slot has no menu, the operation is a no-op and still returns `204`.

#### `POST /slots/{id}/tables`

Adds tables to the slot `id` from a [`SlotTablesAdd`](#slottablesadd-object) and answers `200` with the updated [`SlotDetail`](#slotdetail-object). Each table becomes a [`slot_table`](#slot_table) row with all its seats free (`occupied_seats = 0`).

`table_ids` holds the `id` of the tables, not their `number`. [`GET /tables`](#get-tables) shows both.

The request is refused when:

- there is no slot with that `id`
- `table_ids` is empty, or the body is not valid
- the same table is listed twice
- one of the tables doesn't exist
- one of the tables is already in the slot

The errors are listed in [`POST /slots/{id}/tables` errors](#post-slotsidtables-errors), in the order they are checked. All the checks are made before any write, so a refused request adds no table: the request has to be sent again without the wrong ids.

#### `POST /slots/{id}/copy`

Copies the tables of the slot `id` (the source) into the slot `target_slot_id` of a [`CopySlotRequest`](#copyslotrequest-object) (the target), and answers `200` with the [`SlotDetail`](#slotdetail-object) of the target. It is useful to define a new slot like an existing one, for example the same lunch on another day.

The tables and the menu are copied:

- the tables start with all their seats free in the target, even if they have bookings in the source
- the bookings of the source are not copied
- the source and its times don't change
- the tables the target already has are kept, so more tables can be added before or after the copy
- the target gets the menu of the source. If the source has no menu, the target keeps its own.

The request is refused when:

- the source or the target doesn't exist
- the source and the target are the same slot
- a table of the source is already in the target. Nothing is copied in this case, also not the other tables.
- the source has a menu and the target has already started

If the source has no tables, only its menu is copied and the answer is still a `200`.

#### `POST /slots/week/copy`

Copies every slot in the week containing `source_week` into `number_of_weeks` consecutive weeks starting with the week containing `target_week`. Either date can be any day of its week; weeks run Monday through Sunday. The target week must be in the future and after the source week. The route answers `201` with the newly created slots and their IDs.

Each copied slot keeps the same weekday, local start/end time, and assigned tables. Its seats start free, and bookings are never copied. Existing slots in each destination week are fully replaced when none of them has a booking. If any destination week contains a booking, the request fails with `409` and leaves all destination weeks unchanged. An empty source week is refused with `400`.

Example request:

```json
{
  "source_week": "2030-01-07",
  "target_week": "2030-02-04",
  "number_of_weeks": 4
}
```

#### `POST /hike`

Registers a hike of the logged-in hiker from a [`HikeCreate`](#hikecreate-object), and answers `201` with a [`HikePublic`](#hikepublic-object). The points and the party are optional.

The request is refused when:

- `expected_arrival` is not after `start_time`
- the hike has already started: it must be registered before its departure
- it overlaps another hike of the same hiker that has not arrived yet. A hike can start exactly when another one is expected to end.
- one of the points doesn't exist

The errors are listed in [`POST /hike` errors](#post-hike-errors), in the order they are checked. The hike, its points and its party are saved in one transaction, so a refused hike saves nothing.

The Postman collections [`MH_E2E_excursion.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_excursion.postman_collection.json) and [`MH_E2E_party_members.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_party_members.postman_collection.json) test the hiker's routes.

#### `GET /hike/mine`

Returns all the hikes of the logged-in hiker as a list of [`HikePublic`](#hikepublic-object), from the latest `start_time` to the earliest. Past and arrived hikes are included.

#### `PUT /hike/{hike_id}/party`

Replaces the party of a hike of the logged-in hiker from a [`PartyDetails`](#partydetails-object), and answers `200` with the updated [`HikePublic`](#hikepublic-object).

The body is the complete new party: the old members are deleted, and a field left out is cleared. To add one person, send the current members too. `{}` removes the size and all the members.

The party can be changed until the hike starts. After that, or once the arrival is confirmed, the answer is a [`409`](#put-hikehike_idparty-errors). A hike that doesn't exist or belongs to another hiker gets a `404`.

#### `POST /hike/{hike_id}/safeArrival`

Confirms that the logged-in hiker has arrived safely. It has no body, sets `arrived` to `true` and answers `200` with the [`HikePublic`](#hikepublic-object). A hike that doesn't exist or belongs to another hiker gets a [`404`](#post-hikehike_idsafearrival-errors).

The hike leaves [`GET /hike/active`](#get-hikeactive). If it already had overdue alerts:

- the alerts go back to not acknowledged, so the staff see in [`GET /hike/overdue`](#get-hikeoverdue) that the hiker is back
- after the commit, a `Hike #<id> - <hiker> - arrived safely` email is sent to the wardens. If it can't be sent, the error is only logged.

The server doesn't check the times or whether the arrival was already confirmed. Calling it again is not an error, but on a hike with alerts it repeats the two steps above.

#### `GET /hike/popular`

Returns the popular hikes suggested by the staff as a list of [`PopularHikePublic`](#popularhikepublic-object), the shortest first. Any logged-in user can call it.

#### `POST /hike/popular`

Lets the staff add a popular hike from a [`PopularHikeCreate`](#popularhikecreate-object), and answers `201` with a [`PopularHikePublic`](#popularhikepublic-object). A popular hike is a template: it has an average duration, but no hiker and no times.

The name must not be used by another popular hike, ignoring the case. The hike needs at least one point, and all of them must be points of interest, not hikers' own points. See [`POST /hike/popular` errors](#post-hikepopular-errors).

#### `POST /hike/popular/copy`

Registers a hike of the logged-in hiker that follows a popular one. The body is a [`HikeCopy`](#hikecopy-object) with the `id` of the popular hike, the hiker's own times and, optionally, the party. The answer is a `201` with a [`HikePublic`](#hikepublic-object).

The name, the destination, the description and the points come from the popular hike. The times are checked as in [`POST /hike`](#post-hike), but `expected_arrival` is not compared with the average duration. An `id` that is not a popular hike gets a [`404`](#post-hikepopularcopy-errors).

#### `GET /hike/active`

Returns the hikes in progress as a list of [`ActiveHikePublic`](#activehikepublic-object), the earliest expected arrival first. A hike is in the list from five minutes before its start until the hiker confirms the arrival, so late hikes stay in it.

The response has `Cache-Control: no-store`, so a page that polls it always gets the current state. The Postman collection [`MH_E2E_active_hikes.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_active_hikes.postman_collection.json) tests this route.

#### `GET /hike/overdue`

Returns the hikes with at least one overdue alert as a list of [`OverdueHikePublic`](#overduehikepublic-object), with the contacts of the hiker. Like [`GET /hike/active`](#get-hikeactive), it is never cached.

The list contains, in this order:

1. the hikes whose hiker arrived after an alert (`arrived: true`), as long as the expected arrival was less than 24 hours ago
2. the hikes still missing (`arrived: false`), which stay until the arrival is confirmed

In each group the longest delay comes first.

**How overdue hikes are found**

`check_overdue_hikes` in [`services/hike.py`](../backend/app/services/hike.py) runs every 15 seconds while the backend is on. When a hike is at least two hours late, it adds a [`notification`](#notification) for each full hour of delay, from 2 to 6, and emails the latest one to every warden (`Overdue hike #<id> - <hiker> - <hours>h late`). Employees see the list but don't get the email.

After a restart, the missing hours of a hike are added too, with a single email. A hike that reaches seven hours of delay while the backend is off gets no new alert.

**How to try it**

Start the backend with `OVERDUE_SEED=true`: at startup the sample hikers get a hike that is five hours late. The Postman collection [`MH_E2E_overdue_hikes.postman_collection.json`](../backend/backend_test/e2e/MH_E2E_overdue_hikes.postman_collection.json) tests this route.

#### `POST /hike/{hike_id}/overdue/ack`

Marks all the alerts of a hike as seen by the staff (the "Got it" of the popup), and answers `204` with no body. The hike stays in [`GET /hike/overdue`](#get-hikeoverdue) with `notified: true`. The acknowledgement is shared by all the staff.

`notified` goes back to `false` when the delay reaches the next hour, up to the sixth, and when the hiker confirms the arrival. A hike without alerts gets a [`404`](#post-hikehike_idoverdueack-errors).

#### `GET /point`

Returns the points of interest as a list of [`PointPublic`](#pointpublic-object), in alphabetical order. Any logged-in user can call it. The hikers' own points are not in the list.

#### `POST /point`

Lets the staff add a point of interest from a [`PointCreate`](#pointcreate-object), and answers `201` with a [`PointPublic`](#pointpublic-object) that has `predefined: true`. If another point of interest has the same name, ignoring the case, the answer is a [`409`](#post-point-errors).

#### `POST /point/custom`

Lets a hiker add their own point, to use in [`POST /hike`](#post-hike). The body is a [`PointCreate`](#pointcreate-object), and the answer is a `201` with a [`PointPublic`](#pointpublic-object) that has `predefined: false`.

The name can't be the one of a point of interest, or the answer is a [`409`](#post-pointcustom-errors): use that point instead. Two custom points can have the same name. No route lists the custom points, so the client must keep the `id` of the answer.

### Objects

The objects used by the routes, defined in [`models/table.py`](../backend/app/models/table.py), [`models/menu.py`](../backend/app/models/menu.py), [`models/slot.py`](../backend/app/models/slot.py), [`models/booking.py`](../backend/app/models/booking.py), [`models/booking_requirement.py`](../backend/app/models/booking_requirement.py), [`models/auth.py`](../backend/app/models/auth.py), [`models/user.py`](../backend/app/models/user.py) and [`models/hike.py`](../backend/app/models/hike.py):

| Object                                                         | Used by                                                                                                                                                                                                                                                                                                               | Built from                                                                                                                                  |
|----------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| [`Table`](#table-object)                                       | Returned by [`GET /tables`](#get-tables), [`POST /tables`](#post-tables)                                                                                                                                                                                                                                              | [`table`](#table)                                                                                                                           |
| [`TableCreate`](#tablecreate-object)                           | Body of [`POST /tables`](#post-tables)                                                                                                                                                                                                                                                                                | -                                                                                                                                           |
| [`MenuCreate`](#menucreate-object)                             | Body of [`POST /menus`](#post-menus)                                                                                                                                                                                                                                                                                  | -                                                                                                                                           |
| [`MenuPatch`](#menupatch-object)                               | Body of [`PATCH /menus/{id}`](#patch-menusid)                                                                                                                                                                                                                                                                         | -                                                                                                                                           |
| [`SlotMenuUpdate`](#slotmenuupdate-object)                     | Body of [`PUT /slots/{id}/menu`](#put-slotsidmenu)                                                                                                                                                                                                                                                                    | -                                                                                                                                           |
| [`PublicMenu`](#publicmenu-object)                             | Returned by menu routes                                                                                                                                                                                                                                                                                               | [`menu`](#menu)                                                                                                                             |
| [`Slot`](#slot-object)                                         | Returned by [`GET /slots/week`](#get-slotsweek), [`POST /slots`](#post-slots), [`POST /slots/week/copy`](#post-slotsweekcopy)                                                                                                                                                                                         | [`slot`](#slot)                                                                                                                             |
| [`SlotListItem`](#slotlistitem-object)                         | Returned by [`GET /slots`](#get-slots)                                                                                                                                                                                                                                                                                | [`slot`](#slot)                                                                                                                             |
| [`SlotCreate`](#slotcreate-object)                             | Body of [`POST /slots`](#post-slots)                                                                                                                                                                                                                                                                                  | -                                                                                                                                           |
| [`SlotTablesAdd`](#slottablesadd-object)                       | Body of [`POST /slots/{id}/tables`](#post-slotsidtables)                                                                                                                                                                                                                                                              | -                                                                                                                                           |
| [`CopySlotRequest`](#copyslotrequest-object)                   | Body of [`POST /slots/{id}/copy`](#post-slotsidcopy)                                                                                                                                                                                                                                                                  | -                                                                                                                                           |
| [`CopyWeekScheduleRequest`](#copyweekschedulerequest-object)   | Body of [`POST /slots/week/copy`](#post-slotsweekcopy)                                                                                                                                                                                                                                                                | -                                                                                                                                           |
| [`SlotAvailability`](#slotavailability-object)                 | Returned by [`GET /slot`](#get-slot)                                                                                                                                                                                                                                                                                  | [`slot`](#slot), [`slot_table`](#slot_table), [`table`](#table)                                                                             |
| [`SlotDetail`](#slotdetail-object)                             | Returned by [`GET /slot/{id}`](#get-slotid), [`GET /slots/{id}`](#get-slotsid), [`POST /slots/{id}/tables`](#post-slotsidtables), [`POST /slots/{id}/copy`](#post-slotsidcopy)                                                                                                                                        | [`slot`](#slot)                                                                                                                             |
| [`SlotTableInfo`](#slottableinfo-object)                       | Inside [`SlotDetail`](#slotdetail-object)                                                                                                                                                                                                                                                                             | [`slot_table`](#slot_table), [`table`](#table)                                                                                              |
| [`BookingCreate`](#bookingcreate-object)                       | Body of [`POST /booking`](#post-booking), [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id)                                                                                                                                                                                                              | -                                                                                                                                           |
| [`BookingRequirementCreate`](#bookingrequirementcreate-object) | Inside [`BookingCreate`](#bookingcreate-object), [`BookingUpdate`](#bookingupdate-object), [`BookingDetails`](#bookingdetails-object), [`SlotBooking`](#slotbooking-object)                                                                                                                                           | [`booking_requirement`](#booking_requirement)                                                                                               |
| [`BookingUpdate`](#bookingupdate-object)                       | Body of [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id), [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id)                                                                                                                                                                               | -                                                                                                                                           |
| [`BookingResponse`](#bookingresponse-object)                   | Returned by [`POST /booking`](#post-booking), [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id), [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id), [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id), [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables) | [`booking`](#booking), [`booking_table`](#booking_table), [`slot`](#slot), [`table`](#table)                                                |
| [`BookingDetails`](#bookingdetails-object)                     | Returned by [`GET /booking`](#get-booking)                                                                                                                                                                                                                                                                            | [`booking`](#booking), [`booking_table`](#booking_table), [`slot`](#slot), [`table`](#table), [`booking_requirement`](#booking_requirement) |
| [`SlotBooking`](#slotbooking-object)                           | Returned by [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id)                                                                                                                                                                                                                                                  | [`booking`](#booking), [`user`](#user), [`booking_table`](#booking_table), [`table`](#table), [`booking_requirement`](#booking_requirement) |
| [`BookingTableReassignment`](#bookingtablereassignment-object) | Body of [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables)                                                                                                                                                                                                                                        | -                                                                                                                                           |
| [`AvailabilityResponse`](#availabilityresponse-object)         | Returned by [`GET /availability`](#get-availability)                                                                                                                                                                                                                                                                  | [`slot_table`](#slot_table), [`table`](#table)                                                                                              |
| [`RegisterRequest`](#registerrequest-object)                   | Body of [`POST /register`](#post-register)                                                                                                                                                                                                                                                                            | -                                                                                                                                           |
| [`RegisterRequestEmployee`](#registerrequestemployee-object)   | Body of [`POST /registerHiker`](#post-registerhiker)                                                                                                                                                                                                                                                                  | -                                                                                                                                           |
| [`Guest`](#guest-object)                                       | Body of [`POST /registerGuest`](#post-registerguest)                                                                                                                                                                                                                                                                  | -                                                                                                                                           |
| [`LoginRequest`](#loginrequest-object)                         | Body of [`POST /login`](#post-login)                                                                                                                                                                                                                                                                                  | -                                                                                                                                           |
| [`UserPublic`](#userpublic-object)                             | Returned by [`POST /register`](#post-register), [`POST /login`](#post-login), [`GET /users/me`](#get-usersme)                                                                                                                                                                                                         | [`user`](#user), or the token for [`GET /users/me`](#get-usersme)                                                                           |
| [`UserBookingCreation`](#userbookingcreation-object)           | Returned by [`GET /profileCheck`](#get-profilecheck), [`POST /registerHiker`](#post-registerhiker), [`POST /registerGuest`](#post-registerguest)                                                                                                                                                                      | [`user`](#user)                                                                                                                             |
| [`HikerSearchResult`](#hikersearchresult-object)               | Returned by [`GET /hikers/search`](#get-hikerssearch)                                                                                                                                                                                                                                                                 | [`user`](#user)                                                                                                                             |
| [`TokenResponse`](#tokenresponse-object)                       | Returned by [`POST /token`](#post-token)                                                                                                                                                                                                                                                                              | The token                                                                                                                                   |
| [`ResetPasswordRequest`](#resetpasswordrequest-object)         | Body of [`POST /auth/reset-password`](#post-authreset-password)                                                                                                                                                                                                                                                       | -                                                                                                                                           |
| [`ChangePasswordRequest`](#changepasswordrequest-object)       | Body of [`POST /auth/change-password`](#post-authchange-password)                                                                                                                                                                                                                                                     | -                                                                                                                                           |
| [`HikeCreate`](#hikecreate-object)                             | Body of [`POST /hike`](#post-hike)                                                                                                                                                                                                                                                                                    | -                                                                                                                                           |
| [`HikeCopy`](#hikecopy-object)                                 | Body of [`POST /hike/popular/copy`](#post-hikepopularcopy)                                                                                                                                                                                                                                                            | -                                                                                                                                           |
| [`PopularHikeCreate`](#popularhikecreate-object)               | Body of [`POST /hike/popular`](#post-hikepopular)                                                                                                                                                                                                                                                                     | -                                                                                                                                           |
| [`PartyDetails`](#partydetails-object)                         | Body of [`PUT /hike/{hike_id}/party`](#put-hikehike_idparty)                                                                                                                                                                                                                                                          | -                                                                                                                                           |
| [`PartyMemberCreate`](#partymembercreate-object)               | Inside [`HikeCreate`](#hikecreate-object), [`HikeCopy`](#hikecopy-object), [`PartyDetails`](#partydetails-object)                                                                                                                                                                                                     | -                                                                                                                                           |
| [`HikePublic`](#hikepublic-object)                             | Returned by [`POST /hike`](#post-hike), [`GET /hike/mine`](#get-hikemine), [`PUT /hike/{hike_id}/party`](#put-hikehike_idparty), [`POST /hike/{hike_id}/safeArrival`](#post-hikehike_idsafearrival), [`POST /hike/popular/copy`](#post-hikepopularcopy)                                                               | [`hike`](#hike), [`point`](#point), [`party_member`](#party_member)                                                                         |
| [`PartyMemberPublic`](#partymemberpublic-object)               | Inside [`HikePublic`](#hikepublic-object), [`ActiveHikePublic`](#activehikepublic-object), [`OverdueHikePublic`](#overduehikepublic-object)                                                                                                                                                                           | [`party_member`](#party_member)                                                                                                             |
| [`PopularHikePublic`](#popularhikepublic-object)               | Returned by [`GET /hike/popular`](#get-hikepopular), [`POST /hike/popular`](#post-hikepopular)                                                                                                                                                                                                                        | [`hike`](#hike), [`point`](#point)                                                                                                          |
| [`ActiveHikePublic`](#activehikepublic-object)                 | Returned by [`GET /hike/active`](#get-hikeactive)                                                                                                                                                                                                                                                                     | [`hike`](#hike), [`point`](#point), [`party_member`](#party_member), [`user`](#user)                                                        |
| [`OverdueHikePublic`](#overduehikepublic-object)               | Returned by [`GET /hike/overdue`](#get-hikeoverdue)                                                                                                                                                                                                                                                                   | [`hike`](#hike), [`point`](#point), [`party_member`](#party_member), [`user`](#user), [`notification`](#notification)                       |
| [`PointCreate`](#pointcreate-object)                           | Body of [`POST /point`](#post-point), [`POST /point/custom`](#post-pointcustom)                                                                                                                                                                                                                                       | -                                                                                                                                           |
| [`PointPublic`](#pointpublic-object)                           | Returned by [`GET /point`](#get-point), [`POST /point`](#post-point), [`POST /point/custom`](#post-pointcustom), and inside the hikes                                                                                                                                                                                 | [`point`](#point)                                                                                                                           |

The routes don't use the same time zone. [`SlotAvailability`](#slotavailability-object), [`BookingCreate`](#bookingcreate-object), [`BookingUpdate`](#bookingupdate-object), [`BookingResponse`](#bookingresponse-object), [`BookingDetails`](#bookingdetails-object) and the query of [`GET /availability`](#get-availability) use the hut's local time (`Europe/Rome`). [`SlotDetail`](#slotdetail-object), [`Slot`](#slot-object), [`SlotListItem`](#slotlistitem-object) and the hikes returned by the `/hike` routes use UTC, so the slot at `12:00:00` in `GET /slot` starts at `11:00:00Z` in `GET /slot/{id}` during winter time.

#### `Table` object

A table of the hut, as stored in [`table`](#table).

| Field      | Type   | Description                                                   |
|------------|--------|---------------------------------------------------------------|
| `id`       | int    | Table identifier, used by [`SlotTablesAdd`](#slottablesadd-object) |
| `number`   | int    | Number of the table, shown to hikers in [`BookingResponse`](#bookingresponse-object) |
| `capacity` | int    | Total seats                                                   |
| `location` | string | Where the table is                                            |

```json
{
  "id": 11,
  "number": 11,
  "capacity": 4,
  "location": "Outside"
}
```

#### `TableCreate` object

The body of [`POST /tables`](#post-tables).

| Field      | Type   | Description                                  |
|------------|--------|----------------------------------------------|
| `number`   | int    | Number of the table, greater than `0` and not used by another table |
| `capacity` | int    | Total seats, greater than `0`                |
| `location` | string | Where the table is, at least 1 character     |

```json
{
  "number": 11,
  "capacity": 4,
  "location": "Outside"
}
```

#### `MenuCreate` object

The body of [`POST /menus`](#post-menus), which creates an unassigned menu.

| Field       | Type   | Description                                   |
|-------------|--------|-----------------------------------------------|
| `text_menu` | string | Markdown text, from 1 to 2,000 characters     |
| `predefined` | bool  | Whether to include the menu in `GET /menus`; defaults to `false` |

#### `MenuPatch` object

The body of [`PATCH /menus/{id}`](#patch-menusid). Include at least one field; only supplied fields are changed.

| Field       | Type           | Description                                       |
|-------------|----------------|---------------------------------------------------|
| `text_menu` | string or null | New Markdown text, from 1 to 2,000 characters     |
| `predefined` | bool or null  | Whether to include the menu in `GET /menus`       |

Null values are not accepted. The menu must not be associated with any slot.

#### `SlotMenuUpdate` object

The body of [`PUT /slots/{id}/menu`](#put-slotsidmenu). At least one of `source_menu_id` or `text_menu` is required.

| Field            | Type           | Description                                             |
|------------------|----------------|---------------------------------------------------------|
| `source_menu_id` | int or null    | Existing menu to reuse; if set, must be greater than `0` |
| `text_menu`      | string or null | Markdown text, from 1 to 2,000 characters               |
| `predefined`     | bool           | Mark a newly created menu as reusable; defaults to `false` |

Use `source_menu_id` alone to reuse its menu row, `text_menu` alone to create a new menu, or both to create a modified menu based on the source. When both fields are sent, `text_menu` is the complete final text, not a patch. If it equals the source text, the source row is reused; otherwise a new row is created. The `predefined` option only applies when a new row is created. Editing a shared menu for one slot uses copy-on-write.

#### `PublicMenu` object

The menu returned by menu routes.

| Field       | Type   | Description                                      |
|-------------|--------|--------------------------------------------------|
| `id`        | int    | Menu identifier                                  |
| `text_menu` | string | Markdown text                                    |
| `predefined` | bool  | Whether this menu appears in `GET /menus`        |
| `is_editable` | bool | Whether no slot currently references this menu   |

`is_editable` is computed for each response and is not stored. It is `false` as long as any slot references the menu, including a past slot.

#### `Slot` object

A slot without its tables, as stored in [`slot`](#slot). Use [`GET /slots/{id}`](#get-slotsid) to see its tables.

| Field        | Type     | Description                                    |
|--------------|----------|------------------------------------------------|
| `id`         | int      | Slot identifier                                |
| `start_time` | datetime | Start of the slot                              |
| `end_time`   | datetime | End of the slot                                |
| `created_by` | int      | Id of the [`user`](#user) who defined the slot |
| `menu_id`    | int or null | Id of the [`menu`](#menu) assigned to the slot |

```json
{
  "id": 4,
  "start_time": "2026-11-08T11:00:00Z",
  "end_time": "2026-11-08T12:30:00Z",
  "created_by": 1,
  "menu_id": 3
}
```

#### `SlotListItem` object

One slot in the list of [`GET /slots`](#get-slots). It is like [`Slot`](#slot-object), but `menu_id` is `-1` instead of `null` when the slot has no menu.

| Field        | Type     | Description                                    |
|--------------|----------|------------------------------------------------|
| `id`         | int      | Slot identifier                                |
| `start_time` | datetime | Start of the slot, in UTC                      |
| `end_time`   | datetime | End of the slot, in UTC                        |
| `created_by` | int      | Id of the [`user`](#user) who defined the slot |
| `menu_id`    | int      | Id of the [`menu`](#menu) of the slot, or `-1` |

#### `SlotCreate` object

The body of [`POST /slots`](#post-slots).

| Field        | Type     | Description                                         |
|--------------|----------|-----------------------------------------------------|
| `start_time` | datetime | Start of the slot, with its UTC offset              |
| `end_time`   | datetime | End of the slot, with its UTC offset. Must be after `start_time` |

```json
{
  "start_time": "2026-11-08T12:00:00+01:00",
  "end_time": "2026-11-08T13:30:00+01:00"
}
```

The hut's offset is `+01:00` in winter time and `+02:00` in summer time.

#### `SlotTablesAdd` object

The body of [`POST /slots/{id}/tables`](#post-slotsidtables).

| Field       | Type        | Description                                                       |
|-------------|-------------|-------------------------------------------------------------------|
| `table_ids` | list of int | The `id` of the [`Table`](#table-object)s to add, at least one, each only once |

```json
{
  "table_ids": [1, 2, 3, 4, 5, 6]
}
```

#### `CopySlotRequest` object

The body of [`POST /slots/{id}/copy`](#post-slotsidcopy).

| Field            | Type | Description                                                  |
|------------------|------|--------------------------------------------------------------|
| `target_slot_id` | int  | Id of the slot that receives the tables, greater than `0`    |

```json
{
  "target_slot_id": 5
}
```

#### `CopyWeekScheduleRequest` object

The body of [`POST /slots/week/copy`](#post-slotsweekcopy).

| Field              | Type | Description                                                    |
|--------------------|------|----------------------------------------------------------------|
| `source_week`       | date | Any date in the week to copy (weeks run Monday through Sunday) |
| `target_week`       | date | Any date in the first destination week; must be future and after `source_week` |
| `number_of_weeks`   | int  | Number of consecutive destination weeks to replace; greater than `0` |

```json
{
  "source_week": "2030-01-07",
  "target_week": "2030-02-04",
  "number_of_weeks": 4
}
```

#### `SlotAvailability` object

One slot open for booking, with its free seats across all its tables.

| Field             | Type | Description                                           |
|-------------------|------|-------------------------------------------------------|
| `id`              | int  | Slot identifier                                       |
| `date`            | date | Day of the slot, in the hut's local time              |
| `time`            | time | Start of the slot, in the hut's local time            |
| `available_seats` | int  | Free seats, summed over all the tables of the slot    |
| `menu_id`         | int  | Id of the [`menu`](#menu) of the slot, or `-1`        |

```json
{
  "id": 1,
  "date": "2026-10-31",
  "time": "12:00:00",
  "available_seats": 35,
  "menu_id": 3
}
```

#### `SlotDetail` object

| Field        | Type                                              | Description                                 |
|--------------|---------------------------------------------------|---------------------------------------------|
| `id`         | int                                               | Slot identifier                             |
| `start_time` | datetime                                          | Start of the slot, in UTC                   |
| `end_time`   | datetime                                          | End of the slot, in UTC                     |
| `created_by` | int                                               | Id of the [`user`](#user) who defined the slot |
| `menu_id`    | int or null                                       | Id of the [`menu`](#menu) of the slot       |
| `text_menu`  | string or null                                    | Text of the menu of the slot                |
| `tables`     | list of [`SlotTableInfo`](#slottableinfo-object)  | The tables offered in the slot              |

```json
{
  "id": 1,
  "start_time": "2026-10-31T11:00:00Z",
  "end_time": "2026-10-31T12:30:00Z",
  "created_by": 1,
  "menu_id": 3,
  "text_menu": "Polenta Menu\n- Starters\n  - ...",
  "tables": [
    { "id": 1, "table_id": 1, "seats_booked": 4, "seats_free": 0 },
    { "id": 2, "table_id": 2, "seats_booked": 0, "seats_free": 4 }
  ]
}
```

#### `SlotTableInfo` object

One table offered in the slot, with how many of its seats are still free.

| Field          | Type | Description                                                  |
|----------------|------|--------------------------------------------------------------|
| `id`           | int  | Id of the [`slot_table`](#slot_table) row                    |
| `table_id`     | int  | Id of the [`table`](#table) offered                          |
| `seats_booked` | int  | Seats already taken (`occupied_seats`)                       |
| `seats_free`   | int  | Seats still available (`capacity - occupied_seats`)          |

#### `BookingCreate` object

The body of [`POST /booking`](#post-booking) and [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id).

| Field          | Type | Required | Description                                                                |
|----------------|------|----------|----------------------------------------------------------------------------|
| `date`         | date | Yes      | Day of the slot, in the hut's local time                                   |
| `time`         | time | Yes      | Start of the slot, in the hut's local time (`12:00` and `12:00:00` both work) |
| `party_size`   | int  | Yes      | Number of people, greater than `0`                                         |
| `requirements` | list of [`BookingRequirementCreate`](#bookingrequirementcreate-object) | No | Needs of the party, such as allergies. Empty by default. They are saved in the [`booking_requirement`](#booking_requirement) table and shown in the confirmation email |

```json
{
  "date": "2026-10-31",
  "time": "13:30:00",
  "party_size": 11,
  "requirements": [
    { "allergies": true, "description": "One person is allergic to nuts" }
  ]
}
```

#### `BookingRequirementCreate` object

One need of the party.

| Field         | Type           | Required | Description                                  |
|---------------|----------------|----------|----------------------------------------------|
| `allergies`   | bool           | No       | `true` if it is about an allergy. Default `false` |
| `description` | string or null | No       | Free text                                    |

#### `BookingUpdate` object

The body of [`PATCH /booking/{booking_id}`](#patch-bookingbooking_id) and [`PATCH /booking/staff/{booking_id}`](#patch-bookingstaffbooking_id). Every field is optional, and a field left out keeps its current value.

| Field          | Type                                                              | Description                                                         |
|----------------|-------------------------------------------------------------------|---------------------------------------------------------------------|
| `date`         | date or null                                                      | Day of the new slot, in the hut's local time. Must be sent with `time` |
| `time`         | time or null                                                      | Start of the new slot, in the hut's local time. Must be sent with `date` |
| `party_size`   | int or null                                                       | New number of people, greater than `0`                              |
| `requirements` | list of [`BookingRequirementCreate`](#bookingrequirementcreate-object) or null | Replaces all the requirements. `[]` removes them all     |

```json
{
  "date": "2026-11-08",
  "time": "12:00:00",
  "party_size": 4
}
```

#### `BookingResponse` object

The booking just created or changed, with the tables assigned to the party. It doesn't contain the requirements. It is built by `booking_response` in [`services/booking.py`](../backend/app/services/booking.py), not by a model, so `/docs` doesn't show its fields.

| Field             | Type          | Description                                      |
|-------------------|---------------|--------------------------------------------------|
| `id`              | int           | Booking identifier                               |
| `date`            | date          | Day of the slot, in the hut's local time         |
| `time`            | time          | Start of the slot, in the hut's local time       |
| `party_size`      | int           | Number of people                                 |
| `tables`          | list          | The tables assigned, one item per table          |
| `tables[].number` | int           | `number` of the [`table`](#table), not its `id`  |
| `tables[].seats`  | int           | Seats assigned to the party on that table        |

```json
{
  "id": 11,
  "date": "2026-10-31",
  "time": "13:30:00",
  "party_size": 11,
  "tables": [
    { "number": 3, "seats": 6 },
    { "number": 4, "seats": 5 }
  ]
}
```

#### `BookingDetails` object

One booking of the hiker, as returned by [`GET /booking`](#get-booking). Unlike [`BookingResponse`](#bookingresponse-object), it has the end of the slot and the requirements.

| Field             | Type                                                              | Description                                     |
|-------------------|-------------------------------------------------------------------|-------------------------------------------------|
| `id`              | int                                                               | Booking identifier, used by [`PATCH`](#patch-bookingbooking_id) and [`DELETE /booking/{booking_id}`](#delete-bookingbooking_id) |
| `party_size`      | int                                                               | Number of people                                |
| `slot_date`       | date                                                              | Day of the slot, in the hut's local time        |
| `slot_time_start` | time                                                              | Start of the slot, in the hut's local time      |
| `slot_time_end`   | time                                                              | End of the slot, in the hut's local time        |
| `tables`          | list                                                              | The tables assigned, one item per table         |
| `tables[].number` | int                                                               | `number` of the [`table`](#table), not its `id` |
| `tables[].seats`  | int                                                               | Seats assigned to the party on that table       |
| `requirements`    | list of [`BookingRequirementCreate`](#bookingrequirementcreate-object) | Needs of the party, possibly empty         |

```json
{
  "id": 11,
  "party_size": 11,
  "slot_date": "2026-10-31",
  "slot_time_start": "13:30:00",
  "slot_time_end": "15:00:00",
  "tables": [
    { "number": 3, "seats": 6 },
    { "number": 4, "seats": 5 }
  ],
  "requirements": [
    { "allergies": true, "description": "One person is allergic to nuts" }
  ]
}
```

#### `SlotBooking` object

One booking of a slot as the staff see it, returned by [`GET /booking/slot/{slot_id}`](#get-bookingslotslot_id).

| Field                    | Type                                                                   | Description                                                                                                               |
|--------------------------|------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| `id`                     | int                                                                    | Booking identifier                                                                                                        |
| `hiker_id`               | int                                                                    | Id of the [`user`](#user) who has the booking                                                                             |
| `hiker_name`             | string                                                                 | First name of the hiker                                                                                                   |
| `hiker_surname`          | string                                                                 | Last name of the hiker                                                                                                    |
| `party_size`             | int                                                                    | Number of people                                                                                                          |
| `tables`                 | list                                                                   | The tables of the party, ordered by `number`                                                                              |
| `tables[].slot_table_id` | int                                                                    | Id of the [`slot_table`](#slot_table) row, used by [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables) |
| `tables[].number`        | int                                                                    | `number` of the [`table`](#table), not its `id`                                                                           |
| `tables[].seats`         | int                                                                    | Seats assigned to the party on that table                                                                                 |
| `requirements`           | list of [`BookingRequirementCreate`](#bookingrequirementcreate-object) | Needs of the party, possibly empty                                                                                        |

```json
{
  "id": 11,
  "hiker_id": 3,
  "hiker_name": "Anna",
  "hiker_surname": "Rossi",
  "party_size": 7,
  "tables": [
    { "slot_table_id": 41, "number": 1, "seats": 1 },
    { "slot_table_id": 43, "number": 3, "seats": 6 }
  ],
  "requirements": [
    { "allergies": true, "description": "One person is allergic to nuts" }
  ]
}
```

#### `BookingTableReassignment` object

The body of [`PATCH /booking/{booking_id}/tables`](#patch-bookingbooking_idtables): the complete new assignment of the party.

| Field                         | Type | Description                                                                                                                                                                                                                        |
|-------------------------------|------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `assignments`                 | list | The tables to use, at least one, each only once                                                                                                                                                                                    |
| `assignments[].slot_table_id` | int  | Id of the [`slot_table`](#slot_table) row, greater than `0`. It is the `slot_table_id` of [`SlotBooking`](#slotbooking-object) and the `id` of [`SlotTableInfo`](#slottableinfo-object), not the `id` or the `number` of the table |
| `assignments[].seats_booked`  | int  | Seats to use on that table, greater than `0`. The total must be the `party_size` of the booking                                                                                                                                    |

```json
{
  "assignments": [
    { "slot_table_id": 41, "seats_booked": 3 },
    { "slot_table_id": 43, "seats_booked": 4 }
  ]
}
```

#### `AvailabilityResponse` object

The answer of [`GET /availability`](#get-availability): whether the party fits, and the tables it would get.

| Field             | Type | Description                                                        |
|-------------------|------|--------------------------------------------------------------------|
| `available`       | bool | `true` if the slot has enough free seats for the party             |
| `tables`          | list | The tables the party would get, one item per table. Empty when `available` is `false` |
| `tables[].number` | int  | `number` of the [`table`](#table), not its `id`                    |
| `tables[].seats`  | int  | Seats the party would get on that table                            |

```json
{
  "available": true,
  "tables": [
    { "number": 3, "seats": 6 },
    { "number": 4, "seats": 5 }
  ]
}
```

When the party doesn't fit:

```json
{
  "available": false,
  "tables": []
}
```

#### `RegisterRequest` object

The body of [`POST /register`](#post-register).

| Field               | Type           | Required | Description                         |
|---------------------|----------------|----------|-------------------------------------|
| `name`              | string         | Yes      | First name, at least 1 character    |
| `surname`           | string         | Yes      | Last name, at least 1 character     |
| `email`             | string         | Yes      | A valid email address               |
| `mobile_number`     | string         | Yes      | Mobile number, at least 1 character |
| `password`          | string         | Yes      | Password, at least 8 characters     |
| `notes`             | string or null | No       | Free notes                          |
| `emergency_contact` | string         | Yes      | Emergency contact, at least 1 character |

```json
{
  "name": "Mario",
  "surname": "Verdi",
  "email": "mario.verdi@mail.example",
  "mobile_number": "+39 333 111 2222",
  "password": "a-long-password",
  "notes": "Vegetarian meals preferred.",
  "emergency_contact": "+39 333 333 4444 - Lucia Verdi"
}
```

#### `RegisterRequestEmployee` object

The body of [`POST /registerHiker`](#post-registerhiker). It is a [`RegisterRequest`](#registerrequest-object) without `password`, because the server generates it.

| Field               | Type           | Required | Description                         |
|---------------------|----------------|----------|-------------------------------------|
| `name`              | string         | Yes      | First name, at least 1 character    |
| `surname`           | string         | Yes      | Last name, at least 1 character     |
| `email`             | string         | Yes      | A valid email address               |
| `mobile_number`     | string         | Yes      | Mobile number, at least 1 character |
| `notes`             | string or null | No       | Free notes                          |
| `emergency_contact` | string         | Yes      | Emergency contact, at least 1 character |

```json
{
  "name": "Mario",
  "surname": "Verdi",
  "email": "mario.verdi@mail.example",
  "mobile_number": "+39 333 111 2222",
  "emergency_contact": "+39 333 333 4444 - Lucia Verdi"
}
```

#### `Guest` object

The body of [`POST /registerGuest`](#post-registerguest). All the fields are required. Their length is not checked, so an empty string is accepted.

| Field           | Type   | Description   |
|-----------------|--------|---------------|
| `name`          | string | First name    |
| `surname`       | string | Last name     |
| `mobile_number` | string | Mobile number |

```json
{
  "name": "Lucia",
  "surname": "Verdi",
  "mobile_number": "+39 333 333 4444"
}
```

#### `LoginRequest` object

The body of [`POST /login`](#post-login).

| Field      | Type   | Description           |
|------------|--------|-----------------------|
| `email`    | string | A valid email address |
| `password` | string | The password          |

```json
{
  "email": "anna.rossi@mail.example",
  "password": "hiker"
}
```

#### `UserPublic` object

What the API shows about a user. It never contains the email, the id or the password hash.

| Field      | Type   | Description                     |
|------------|--------|---------------------------------|
| `username` | string | Username                        |
| `role`     | string | `Hiker`, `Warden` or `Employee` |
| `must_change_password` | bool | `true` if the user must change the password first |

```json
{
  "username": "anna.rossi",
  "role": "Hiker",
  "must_change_password": false
}
```

#### `UserBookingCreation` object

What the staff routes show about a hiker they can book for.

| Field      | Type           | Description                                                         |
|------------|----------------|---------------------------------------------------------------------|
| `id`       | int            | Id of the [`user`](#user), to use as `hiker_id` in [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id) |
| `email`    | string or null | Email address. `null` for a guest                                   |
| `role`     | string         | Always `Hiker` for these routes                                     |
| `is_guest` | bool           | `true` for a guest, who has no account                              |

```json
{
  "id": 5,
  "email": "mario.verdi@mail.example",
  "role": "Hiker",
  "is_guest": false
}
```

#### `HikerSearchResult` object

One hiker found by [`GET /hikers/search`](#get-hikerssearch).

| Field           | Type           | Description                                                                                                       |
|-----------------|----------------|-------------------------------------------------------------------------------------------------------------------|
| `id`            | int            | Id of the [`user`](#user), to use as `hiker_id` in [`POST /booking/hiker/{hiker_id}`](#post-bookinghikerhiker_id) |
| `name`          | string         | First name                                                                                                        |
| `surname`       | string         | Last name                                                                                                         |
| `email`         | string or null | Email address                                                                                                     |
| `mobile_number` | string         | Mobile number                                                                                                     |

```json
{
  "id": 3,
  "name": "Anna",
  "surname": "Rossi",
  "email": "anna.rossi@mail.example",
  "mobile_number": "+39 333 345 6789"
}
```

#### `TokenResponse` object

The answer of [`POST /token`](#post-token). It is built directly in [`routers/auth.py`](../backend/app/routers/auth.py), not by a model, so `/docs` doesn't show its fields.

| Field          | Type   | Description                                     |
|----------------|--------|-------------------------------------------------|
| `access_token` | string | The signed token, to send as a Bearer token     |
| `token_type`   | string | Always `bearer`                                 |

```json
{
  "access_token": "<token>",
  "token_type": "bearer"
}
```

#### `ResetPasswordRequest` object

The body of [`POST /auth/reset-password`](#post-authreset-password).

| Field          | Type   | Description                                         |
|----------------|--------|-----------------------------------------------------|
| `token`        | string | The `token` of the reset link, at least 1 character |
| `new_password` | string | The new password, at least 8 characters             |

```json
{
  "token": "<token from the email>",
  "new_password": "a-new-long-password"
}
```

#### `ChangePasswordRequest` object

The body of [`POST /auth/change-password`](#post-authchange-password).

| Field              | Type   | Description                                  |
|--------------------|--------|----------------------------------------------|
| `current_password` | string | The current password, at least 1 character   |
| `new_password`     | string | The new password, at least 8 characters      |

```json
{
  "current_password": "hiker",
  "new_password": "a-new-long-password"
}
```

#### `HikeCreate` object

The body of [`POST /hike`](#post-hike).

| Field              | Type                                                             | Required | Description                                                                                   |
|--------------------|------------------------------------------------------------------|----------|-----------------------------------------------------------------------------------------------|
| `name`             | string                                                           | Yes      | Name of the hike                                                                              |
| `destination_name` | string                                                           | Yes      | Where the hike goes                                                                           |
| `description`      | string or null                                                   | No       | Free text. A blank one is saved as `null`                                                     |
| `start_time`       | datetime                                                         | Yes      | Departure. Without a UTC offset it is read in the hut's local time                            |
| `expected_arrival` | datetime                                                         | Yes      | Expected arrival, after `start_time`. Without a UTC offset it is read in the hut's local time |
| `point_ids`        | list of int or null                                              | No       | The `id` of the points of the route, in order, each only once                                 |
| `party_size`       | int or null                                                      | No       | Number of people, greater than `0`                                                            |
| `party_members`    | list of [`PartyMemberCreate`](#partymembercreate-object) or null | No       | The people hiking with the hiker, not more than `party_size` if it is given                   |

```json
{
  "name": "Walk to the lake",
  "destination_name": "Lago Nero",
  "start_time": "2026-11-08T08:00:00",
  "expected_arrival": "2026-11-08T16:00:00",
  "point_ids": [1, 4, 9],
  "party_size": 2,
  "party_members": [
    { "name": "Lucia", "surname": "Verdi", "phone_number": "+39 333 333 4444" }
  ]
}
```

#### `HikeCopy` object

The body of [`POST /hike/popular/copy`](#post-hikepopularcopy).

| Field              | Type                                                             | Required | Description                                                                                   |
|--------------------|------------------------------------------------------------------|----------|-----------------------------------------------------------------------------------------------|
| `hike_id`          | int                                                              | Yes      | Id of the popular hike, from [`GET /hike/popular`](#get-hikepopular)                          |
| `start_time`       | datetime                                                         | Yes      | Departure. Without a UTC offset it is read in the hut's local time                            |
| `expected_arrival` | datetime                                                         | Yes      | Expected arrival, after `start_time`. Without a UTC offset it is read in the hut's local time |
| `party_size`       | int or null                                                      | No       | Number of people, greater than `0`                                                            |
| `party_members`    | list of [`PartyMemberCreate`](#partymembercreate-object) or null | No       | The people hiking with the hiker, not more than `party_size` if it is given                   |

```json
{
  "hike_id": 2,
  "start_time": "2026-11-08T08:00:00",
  "expected_arrival": "2026-11-08T14:00:00"
}
```

#### `PopularHikeCreate` object

The body of [`POST /hike/popular`](#post-hikepopular).

| Field              | Type           | Required | Description                                                                |
|--------------------|----------------|----------|----------------------------------------------------------------------------|
| `name`             | string         | Yes      | Name of the hike, not used by another popular hike                         |
| `destination_name` | string         | Yes      | Where the hike goes                                                        |
| `description`      | string or null | No       | Free text. A blank one is saved as `null`                                  |
| `duration_minutes` | int            | Yes      | Average duration in minutes, greater than `0`                              |
| `point_ids`        | list of int    | Yes      | The `id` of the points of interest, in order, at least one, each only once |

```json
{
  "name": "Lago Nero",
  "destination_name": "Lago Nero",
  "description": "From Sauze d'Oulx to the lake, passing through Sportinia.",
  "duration_minutes": 300,
  "point_ids": [1, 4, 9]
}
```

#### `PartyDetails` object

The body of [`PUT /hike/{hike_id}/party`](#put-hikehike_idparty). [`HikeCreate`](#hikecreate-object) and [`HikeCopy`](#hikecopy-object) have the same two fields. Both are optional, because the hiker may not know the whole party yet.

| Field           | Type                                                             | Required | Description                                                                 |
|-----------------|------------------------------------------------------------------|----------|-----------------------------------------------------------------------------|
| `party_size`    | int or null                                                      | No       | Number of people, greater than `0`                                          |
| `party_members` | list of [`PartyMemberCreate`](#partymembercreate-object) or null | No       | The people hiking with the hiker, not more than `party_size` if it is given |

```json
{
  "party_size": 3,
  "party_members": [
    { "name": "Lucia", "surname": "Verdi", "phone_number": "+39 333 333 4444" },
    { "name": "Marco", "surname": "Neri" }
  ]
}
```

#### `PartyMemberCreate` object

One person hiking with the hiker.

| Field          | Type           | Required | Description                                  |
|----------------|----------------|----------|----------------------------------------------|
| `name`         | string         | Yes      | First name, not blank                        |
| `surname`      | string         | Yes      | Last name, not blank                         |
| `phone_number` | string or null | No       | Phone number. A blank one is saved as `null` |

#### `HikePublic` object

A hike registered by a hiker.

| Field              | Type                                                     | Description                                       |
|--------------------|----------------------------------------------------------|---------------------------------------------------|
| `id`               | int                                                      | Hike identifier                                   |
| `hiker_id`         | int or null                                              | Id of the [`user`](#user) who registered the hike |
| `name`             | string                                                   | Name of the hike                                  |
| `destination_name` | string                                                   | Where the hike goes                               |
| `description`      | string or null                                           | Free text                                         |
| `start_time`       | datetime                                                 | Departure, in UTC                                 |
| `expected_arrival` | datetime                                                 | Expected arrival, in UTC                          |
| `arrived`          | bool                                                     | `true` once the hiker has confirmed the arrival   |
| `suggested`        | bool                                                     | Always `false` for these routes                   |
| `points`           | list of [`PointPublic`](#pointpublic-object)             | The points of the route, in order                 |
| `party_size`       | int or null                                              | Number of people, if known                        |
| `party_members`    | list of [`PartyMemberPublic`](#partymemberpublic-object) | The people hiking with the hiker, possibly empty  |

```json
{
  "id": 12,
  "hiker_id": 3,
  "name": "Walk to the lake",
  "destination_name": "Lago Nero",
  "description": null,
  "start_time": "2026-11-08T07:00:00Z",
  "expected_arrival": "2026-11-08T15:00:00Z",
  "arrived": false,
  "suggested": false,
  "points": [
    { "id": 1, "name": "Sauze d'Oulx", "predefined": true }
  ],
  "party_size": 2,
  "party_members": [
    { "id": 5, "name": "Lucia", "surname": "Verdi", "phone_number": "+39 333 333 4444" }
  ]
}
```

#### `PartyMemberPublic` object

A [`PartyMemberCreate`](#partymembercreate-object) with its `id` (int).

#### `PopularHikePublic` object

A hike suggested by the staff.

| Field              | Type                                         | Description                                             |
|--------------------|----------------------------------------------|---------------------------------------------------------|
| `id`               | int                                          | Hike identifier, used by [`HikeCopy`](#hikecopy-object) |
| `name`             | string                                       | Name of the hike                                        |
| `destination_name` | string                                       | Where the hike goes                                     |
| `description`      | string or null                               | Free text                                               |
| `duration_minutes` | int                                          | Average duration in minutes                             |
| `points`           | list of [`PointPublic`](#pointpublic-object) | The points of the route, in order                       |

#### `ActiveHikePublic` object

A [`HikePublic`](#hikepublic-object) with the hiker's data, returned by [`GET /hike/active`](#get-hikeactive). It has all its fields and:

| Field            | Type   | Description             |
|------------------|--------|-------------------------|
| `hiker_username` | string | Username of the hiker   |
| `hiker_name`     | string | First name of the hiker |
| `hiker_surname`  | string | Last name of the hiker  |

#### `OverdueHikePublic` object

An [`ActiveHikePublic`](#activehikepublic-object) with the contacts of the hiker and the state of the alerts, returned by [`GET /hike/overdue`](#get-hikeoverdue). It has all its fields and:

| Field                 | Type           | Description                                                                    |
|-----------------------|----------------|--------------------------------------------------------------------------------|
| `hiker_mobile_number` | string         | Mobile number of the hiker                                                     |
| `emergency_contact`   | string or null | Emergency contact of the hiker                                                 |
| `missing_hours`       | int            | Hours of delay of the latest alert, from `2` to `6`. It is not the exact delay |
| `notified`            | bool           | `true` if the staff has acknowledged all the alerts of the hike                |

#### `PointCreate` object

The body of [`POST /point`](#post-point) and [`POST /point/custom`](#post-pointcustom).

| Field  | Type   | Description                                                    |
|--------|--------|----------------------------------------------------------------|
| `name` | string | Name of the point, not blank. The spaces around it are removed |

```json
{
  "name": "Colle Bourget"
}
```

#### `PointPublic` object

| Field        | Type   | Description                                                     |
|--------------|--------|-----------------------------------------------------------------|
| `id`         | int    | Point identifier, used in `point_ids`                           |
| `name`       | string | Name of the point                                               |
| `predefined` | bool   | `true` for a point of interest, `false` for a hiker's own point |

```json
{
  "id": 11,
  "name": "Colle Bourget",
  "predefined": true
}
```

### Errors

The errors each route can return, in the order they are checked: a request with several problems gets only the first error of its list.

The `400`, `401`, `403`, `404` and `409` are returned as `{ "detail": "<message>" }`. For a `422` marked `Automatic`, `detail` is the list of the invalid fields and the message is written by FastAPI. The other `422` have a message like the rest. Each `401` also has the header `WWW-Authenticate: Bearer`, except `User not found` on the `/booking` routes.

Every route limited to some roles can also answer `403 Password change required` when the token has `must_change_password` (see [Authentication](#authentication)). It is checked just before `Not enough permissions` and is not repeated in the tables below.

[`GET /slot`](#get-slot) and [`POST /logout`](#post-logout) never return an error.

#### `GET /slot/{id}` errors

| Code  | Message          | When                   |
|-------|------------------|------------------------|
| `422` | Automatic        | `id` is not an integer |
| `404` | `Slot not found` | No slot with that id   |

#### `GET /availability` errors

A party that doesn't fit is not an error: the answer is a `200` with `available: false`.

| Code  | Message                                                   | When                                                                         |
|-------|-----------------------------------------------------------|------------------------------------------------------------------------------|
| `422` | Automatic                                                 | A parameter is missing or not valid, or `party_size` is `0` or less          |
| `400` | `Slot not available`                                      | No slot starts at that `date` and `time`                                     |
| `400` | `Bookings are closed less than two hours before the slot` | The slot starts less than two hours from now                                 |

#### `POST /booking` errors

| Code  | Message                                                   | When                                                          |
|-------|-----------------------------------------------------------|---------------------------------------------------------------|
| `401` | `Not authenticated`                                       | No cookie or token in the request                             |
| `401` | `Invalid or expired token`                                | The cookie or token is not valid                              |
| `403` | `Not enough permissions`                                  | The user is not a `Hiker`                                     |
| `422` | Automatic                                                 | A field is missing or invalid, or `party_size` is `0` or less |
| `401` | `User not found`                                          | The token is valid but its user no longer exists              |
| `400` | `Slot not available`                                      | No slot starts at that `date` and `time`                      |
| `400` | `Bookings are closed less than two hours before the slot` | The slot starts less than two hours from now                  |
| `409` | `A booking already exists for this slot`                  | The hiker already has a booking for that slot                 |
| `409` | `There are not enough seats for this party`               | The slot doesn't have enough free seats                       |

#### `GET /booking` errors

| Code  | Message                    | When                                             |
|-------|----------------------------|--------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                |
| `401` | `Invalid or expired token` | The cookie or token is not valid                 |
| `403` | `Not enough permissions`   | The user is not a `Hiker`                        |
| `401` | `User not found`           | The token is valid but its user no longer exists |

#### `PATCH /booking/{booking_id}` errors

| Code  | Message                                                          | When                                                               |
|-------|------------------------------------------------------------------|--------------------------------------------------------------------|
| `401` | `Not authenticated`                                              | No cookie or token in the request                                  |
| `401` | `Invalid or expired token`                                       | The cookie or token is not valid                                   |
| `403` | `Not enough permissions`                                         | The user is not a `Hiker`                                          |
| `422` | Automatic                                                        | `booking_id` is not an integer, a field is not valid, or `party_size` is `0` or less |
| `401` | `User not found`                                                 | The token is valid but its user no longer exists                   |
| `404` | `Booking not found`                                              | No booking with that id, or it belongs to another hiker            |
| `400` | `Booking changes must be made at least 48 hours before the slot` | The booked slot starts in less than 48 hours                       |
| `400` | `Date and time must be changed together`                         | Only one of `date` and `time` is sent                              |
| `400` | `Slot not available`                                             | No slot starts at the new `date` and `time`                        |
| `400` | `Bookings are closed less than two hours before the slot`        | The new slot starts in less than two hours                         |
| `400` | `Booking changes must be made at least 48 hours before the slot` | The new slot starts in less than 48 hours                          |
| `409` | `A booking already exists for this slot`                         | The hiker already has another booking in the new slot              |
| `409` | `There are not enough seats for this party`                      | The slot doesn't have enough free seats                            |

#### `DELETE /booking/{booking_id}` errors

| Code  | Message                    | When                                                    |
|-------|----------------------------|---------------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                       |
| `401` | `Invalid or expired token` | The cookie or token is not valid                        |
| `403` | `Not enough permissions`   | The user is not a `Hiker`                               |
| `422` | Automatic                  | `booking_id` is not an integer                          |
| `401` | `User not found`           | The token is valid but its user no longer exists        |
| `404` | `Booking not found`        | No booking with that id, or it belongs to another hiker |

#### `POST /booking/hiker/{hiker_id}` errors

| Code  | Message                                                   | When                                                          |
|-------|-----------------------------------------------------------|---------------------------------------------------------------|
| `401` | `Not authenticated`                                       | No cookie or token in the request                             |
| `401` | `Invalid or expired token`                                | The cookie or token is not valid                              |
| `403` | `Not enough permissions`                                  | The user is not an `Employee` or a `Warden`                   |
| `422` | Automatic                                                 | `hiker_id` is not an integer, a field is missing or invalid, or `party_size` is `0` or less |
| `404` | `Hiker not found`                                         | No user with that id, or the user is not a `Hiker`            |
| `400` | `Slot not available`                                      | No slot starts at that `date` and `time`                      |
| `400` | `Bookings are closed less than two hours before the slot` | The slot starts less than two hours from now                  |
| `409` | `A booking already exists for this slot`                  | The hiker already has a booking for that slot                 |
| `409` | `There are not enough seats for this party`               | The slot doesn't have enough free seats                       |

#### `GET /booking/slot/{slot_id}` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                  | `slot_id` is not an integer                 |
| `404` | `Slot not found`           | No slot with that id                        |

#### `PATCH /booking/staff/{booking_id}` errors

| Code  | Message                                     | When                                                                                 |
|-------|---------------------------------------------|--------------------------------------------------------------------------------------|
| `401` | `Not authenticated`                         | No cookie or token in the request                                                    |
| `401` | `Invalid or expired token`                  | The cookie or token is not valid                                                     |
| `403` | `Not enough permissions`                    | The user is not an `Employee` or a `Warden`                                          |
| `422` | Automatic                                   | `booking_id` is not an integer, a field is not valid, or `party_size` is `0` or less |
| `404` | `Booking not found`                         | No booking with that id                                                              |
| `400` | `Date and time must be changed together`    | Only one of `date` and `time` is sent                                                |
| `400` | `Slot not available`                        | No slot starts at the new `date` and `time`                                          |
| `409` | `A booking already exists for this slot`    | The hiker already has another booking in the new slot                                |
| `409` | `There are not enough seats for this party` | The slot doesn't have enough free seats                                              |

#### `PATCH /booking/{booking_id}/tables` errors

| Code  | Message                                                   | When                                                                                          |
|-------|-----------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| `401` | `Not authenticated`                                       | No cookie or token in the request                                                             |
| `401` | `Invalid or expired token`                                | The cookie or token is not valid                                                              |
| `403` | `Not enough permissions`                                  | The user is not an `Employee` or a `Warden`                                                   |
| `422` | Automatic                                                 | `booking_id` is not an integer, `assignments` is missing or empty, or a number is `0` or less |
| `404` | `Booking not found`                                       | No booking with that id                                                                       |
| `400` | `A slot table cannot be assigned more than once`          | The same `slot_table_id` is listed twice                                                      |
| `400` | `Assigned seats must match the booking party size`        | The sum of `seats_booked` is not the `party_size`                                             |
| `400` | `One or more tables are not assigned to the booking slot` | A `slot_table_id` doesn't exist                                                               |
| `400` | `All tables must belong to the booking slot`              | A `slot_table_id` belongs to another slot                                                     |
| `409` | `There are not enough seats at one or more tables`        | A table doesn't have enough free seats                                                        |

#### `POST /register` errors

| Code  | Message                    | When                                                                                     |
|-------|----------------------------|------------------------------------------------------------------------------------------|
| `422` | Automatic                  | A required field is missing, the email is not valid, or the password is shorter than 8 characters |
| `409` | `Email already registered` | An account already uses that email                                                       |

#### `POST /login` errors

| Code  | Message                   | When                                          |
|-------|---------------------------|-----------------------------------------------|
| `422` | Automatic                 | A field is missing or the email is not valid  |
| `401` | `Wrong email or password` | The email is unknown or the password is wrong |

#### `POST /token` errors

| Code  | Message                      | When                                             |
|-------|------------------------------|--------------------------------------------------|
| `422` | Automatic                    | A field is missing or the body is not form data  |
| `401` | `Wrong username or password` | The email is unknown or the password is wrong    |

#### `GET /users/me` errors

| Code  | Message                    | When                              |
|-------|----------------------------|-----------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request |
| `401` | `Invalid or expired token` | The cookie or token is not valid  |

#### `POST /auth/forgot-password` errors

An unknown email is not an error: the answer is the same `201`.

| Code  | Message   | When                       |
|-------|-----------|----------------------------|
| `422` | Automatic | `user_email` is missing    |

#### `POST /auth/reset-password` errors

| Code  | Message                         | When                                                        |
|-------|---------------------------------|-------------------------------------------------------------|
| `422` | Automatic                       | A field is missing, `token` is empty, or `new_password` is shorter than 8 characters |
| `400` | `Invalid or expired reset link` | The token is unknown, already used or expired, or its user no longer exists |

#### `POST /auth/change-password` errors

| Code  | Message                      | When                                                        |
|-------|------------------------------|-------------------------------------------------------------|
| `401` | `Not authenticated`          | No cookie or token in the request                           |
| `401` | `Invalid or expired token`   | The cookie or token is not valid                            |
| `422` | Automatic                    | A field is missing, `current_password` is empty, or `new_password` is shorter than 8 characters |
| `400` | `Current password is wrong`  | `current_password` is wrong, or the user no longer exists   |

#### `GET /profileCheck` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                  | `email` is missing                          |
| `404` | `hiker not found`          | No `Hiker` has that email                   |

#### `GET /hikers/search` errors

| Code  | Message                    | When                                                                                        |
|-------|----------------------------|---------------------------------------------------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                                                           |
| `401` | `Invalid or expired token` | The cookie or token is not valid                                                            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden`                                                 |
| `422` | Automatic                  | `q` is missing, empty or longer than 100 characters, or `limit` is not between `1` and `50` |

#### `POST /registerHiker` errors

| Code  | Message                    | When                                                         |
|-------|----------------------------|--------------------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                            |
| `401` | `Invalid or expired token` | The cookie or token is not valid                             |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden`                  |
| `422` | Automatic                  | A required field is missing or empty, or the email is not valid |
| `409` | `Email already registered` | An account already uses that email                           |

#### `POST /registerGuest` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                  | A field is missing                          |

#### `DELETE /guests/{guest_id}` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                  | `guest_id` is not an integer                |
| `404` | `guest not found`          | No user with that id, or the user is not a guest |
| `409` | `guest still has bookings` | The guest still has at least one booking    |

#### `GET /tables` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |

#### `POST /tables` errors

| Code  | Message                       | When                                                                         |
|-------|-------------------------------|------------------------------------------------------------------------------|
| `401` | `Not authenticated`           | No cookie or token in the request                                            |
| `401` | `Invalid or expired token`    | The cookie or token is not valid                                             |
| `403` | `Not enough permissions`      | The user is not an `Employee` or a `Warden`                                  |
| `422` | Automatic                     | A field is missing, `number` or `capacity` is `0` or less, or `location` is empty |
| `409` | `Table number already exists` | Another table already has that `number`                                      |

#### `GET /menus` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |

#### `GET /menus/{id}` errors

| Code  | Message          | When                   |
|-------|------------------|------------------------|
| `422` | Automatic        | `id` is not an integer |
| `404` | `Menu not found` | No menu with that id   |

#### `POST /menus` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                  | `text_menu` is missing, blank, or longer than 2,000 characters |

#### `PATCH /menus/{id}` errors

| Code  | Message                                   | When                                        |
|-------|-------------------------------------------|---------------------------------------------|
| `401` | `Not authenticated`                       | No cookie or token in the request           |
| `401` | `Invalid or expired token`                | The cookie or token is not valid            |
| `403` | `Not enough permissions`                  | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                                 | `id` is not an integer, or the patch is empty or contains invalid fields |
| `404` | `Menu not found`                          | No menu with that id                        |
| `409` | `Menu is assigned to one or more slots`   | At least one slot refers to the menu        |

#### `DELETE /menus/{id}` errors

| Code  | Message                                   | When                                        |
|-------|-------------------------------------------|---------------------------------------------|
| `401` | `Not authenticated`                       | No cookie or token in the request           |
| `401` | `Invalid or expired token`                | The cookie or token is not valid            |
| `403` | `Not enough permissions`                  | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                                 | `id` is not an integer                      |
| `404` | `Menu not found`                          | No menu with that id                        |
| `409` | `Menu is assigned to one or more slots`   | At least one slot refers to the menu        |

#### `GET /slots` errors

| Code  | Message                               | When                                        |
|-------|---------------------------------------|---------------------------------------------|
| `401` | `Not authenticated`                   | No cookie or token in the request           |
| `401` | `Invalid or expired token`            | The cookie or token is not valid            |
| `403` | `Not enough permissions`              | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                             | A date is not in the `YYYY-MM-DD` format    |
| `400` | `from_date must not be after to_date` | `from_date` is after `to_date`              |

#### `GET /slots/week` errors

| Code  | Message                    | When                                                |
|-------|----------------------------|-----------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                   |
| `401` | `Invalid or expired token` | The cookie or token is not valid                    |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden`         |
| `422` | Automatic                  | `date` is missing or not in the `YYYY-MM-DD` format |

#### `GET /slots/{id}` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                  | `id` is not an integer                      |
| `404` | `Slot not found`           | No slot with that id                        |

#### `POST /slots` errors

| Code  | Message                    | When                                                                     |
|-------|----------------------------|--------------------------------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                                        |
| `401` | `Invalid or expired token` | The cookie or token is not valid                                         |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden`                              |
| `422` | Automatic                  | A field is missing or not a datetime, or `end_time` is not after `start_time` |
| `409` | `The slot overlaps an existing slot` | Another slot covers part of the same time                      |

#### `POST /slots/{id}/tables` errors

| Code  | Message                                    | When                                          |
|-------|--------------------------------------------|-----------------------------------------------|
| `401` | `Not authenticated`                        | No cookie or token in the request             |
| `401` | `Invalid or expired token`                 | The cookie or token is not valid              |
| `403` | `Not enough permissions`                   | The user is not an `Employee` or a `Warden`   |
| `422` | Automatic                                  | `id` is not an integer, or `table_ids` is missing or empty |
| `404` | `Slot not found`                           | No slot with that id                          |
| `400` | `A table cannot be added twice`            | The same id is in `table_ids` more than once  |
| `404` | `One or more tables not found`             | An id in `table_ids` is not a table           |
| `409` | `A table is already assigned to this slot` | A table is already in the slot                |

#### `POST /slots/{id}/copy` errors

| Code  | Message                                          | When                                                       |
|-------|--------------------------------------------------|------------------------------------------------------------|
| `401` | `Not authenticated`                              | No cookie or token in the request                          |
| `401` | `Invalid or expired token`                       | The cookie or token is not valid                           |
| `403` | `Not enough permissions`                         | The user is not an `Employee` or a `Warden`                |
| `422` | Automatic                                        | `id` is not an integer, or `target_slot_id` is missing or `0` or less |
| `404` | `Source or target slot not found`                | No slot with the `id` of the path or with `target_slot_id` |
| `400` | `Source and target slots must differ`            | `target_slot_id` is the `id` of the path                   |
| `409` | `A table is already assigned to the target slot` | A table of the source is already in the target             |
| `400` | `Cannot change the menu of a started or past slot` | The source has a menu and the target has already started |

#### `POST /slots/week/copy` errors

| Code  | Message                                                       | When                                                         |
|-------|---------------------------------------------------------------|--------------------------------------------------------------|
| `401` | `Not authenticated`                                           | No cookie or token in the request                            |
| `401` | `Invalid or expired token`                                    | The cookie or token is not valid                             |
| `403` | `Not enough permissions`                                      | The user is not an `Employee` or a `Warden`                  |
| `422` | Automatic                                                     | A request field is missing or invalid, or `number_of_weeks` is not positive |
| `400` | `The source week has no slots`                                | No slots start in the selected source week                   |
| `400` | `The target week must be in the future`                       | The selected destination week has already started            |
| `400` | `The target week must be after the source week`               | The destination week is not after the source week            |
| `409` | `A target week contains bookings and cannot be replaced`      | At least one destination week has a booking; no changes are made |
| `409` | `The copied schedule overlaps an existing slot`               | A copied slot overlaps a slot outside the destination weeks  |

#### `PUT /slots/{id}/menu` errors

| Code  | Message                                            | When                                                               |
|-------|----------------------------------------------------|--------------------------------------------------------------------|
| `401` | `Not authenticated`                                | No cookie or token in the request                                  |
| `401` | `Invalid or expired token`                         | The cookie or token is not valid                                   |
| `403` | `Not enough permissions`                           | The user is not an `Employee` or a `Warden`                        |
| `422` | Automatic                                          | `id` is not an integer, or the body has no source or text, or text is blank or over 2,000 characters |
| `404` | `Slot not found`                                   | No slot with that id                                               |
| `400` | `Cannot change the menu of a started or past slot` | The slot has started or is in the past                             |
| `404` | `Menu not found`                                   | `source_menu_id` does not identify an existing menu                |

#### `DELETE /slots/{id}/menu` errors

| Code  | Message                                            | When                                        |
|-------|----------------------------------------------------|---------------------------------------------|
| `401` | `Not authenticated`                                | No cookie or token in the request           |
| `401` | `Invalid or expired token`                         | The cookie or token is not valid            |
| `403` | `Not enough permissions`                           | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                                          | `id` is not an integer                      |
| `404` | `Slot not found`                                   | No slot with that id                        |
| `400` | `Cannot change the menu of a started or past slot` | The slot has started or is in the past      |

#### `POST /hike` errors

| Code  | Message                                            | When                                                                                                                                              |
|-------|----------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| `401` | `Not authenticated`                                | No cookie or token in the request                                                                                                                 |
| `401` | `Invalid or expired token`                         | The cookie or token is not valid                                                                                                                  |
| `403` | `Not enough permissions`                           | The user is not a `Hiker`                                                                                                                         |
| `422` | Automatic                                          | A field is missing or invalid, `expected_arrival` is not after `start_time`, a point is listed twice, or there are more members than `party_size` |
| `422` | `The hike must be registered before its departure` | `start_time` is not in the future                                                                                                                 |
| `409` | `The hike overlaps with another hike of yours`     | The hiker has another hike, not arrived yet, in the same time                                                                                     |
| `404` | `Points not found: [<ids>]`                        | One or more ids in `point_ids` don't exist                                                                                                        |

#### `GET /hike/mine` errors

| Code  | Message                    | When                              |
|-------|----------------------------|-----------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request |
| `401` | `Invalid or expired token` | The cookie or token is not valid  |
| `403` | `Not enough permissions`   | The user is not a `Hiker`         |

#### `PUT /hike/{hike_id}/party` errors

| Code  | Message                                                | When                                                                                         |
|-------|--------------------------------------------------------|----------------------------------------------------------------------------------------------|
| `401` | `Not authenticated`                                    | No cookie or token in the request                                                            |
| `401` | `Invalid or expired token`                             | The cookie or token is not valid                                                             |
| `403` | `Not enough permissions`                               | The user is not a `Hiker`                                                                    |
| `422` | Automatic                                              | `hike_id` is not an integer, a field is invalid, or there are more members than `party_size` |
| `404` | `Hike not found`                                       | No hike with that id, or it belongs to another hiker                                         |
| `409` | `The party can only be changed before the hike starts` | The hike has started, or the arrival is already confirmed                                    |

#### `POST /hike/{hike_id}/safeArrival` errors

| Code  | Message                    | When                                                 |
|-------|----------------------------|------------------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request                    |
| `401` | `Invalid or expired token` | The cookie or token is not valid                     |
| `403` | `Not enough permissions`   | The user is not a `Hiker`                            |
| `422` | Automatic                  | `hike_id` is not an integer                          |
| `404` | `Hike not found`           | No hike with that id, or it belongs to another hiker |

#### `GET /hike/popular` errors

| Code  | Message                    | When                              |
|-------|----------------------------|-----------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request |
| `401` | `Invalid or expired token` | The cookie or token is not valid  |

#### `POST /hike/popular` errors

| Code  | Message                                        | When                                                                                                        |
|-------|------------------------------------------------|-------------------------------------------------------------------------------------------------------------|
| `401` | `Not authenticated`                            | No cookie or token in the request                                                                           |
| `401` | `Invalid or expired token`                     | The cookie or token is not valid                                                                            |
| `403` | `Not enough permissions`                       | The user is not an `Employee` or a `Warden`                                                                 |
| `422` | Automatic                                      | A field is missing or invalid, `duration_minutes` is `0` or less, or `point_ids` is empty or has duplicates |
| `409` | `A popular hike with this name already exists` | Another popular hike has that name, ignoring the case                                                       |
| `404` | `Points not found: [<ids>]`                    | One or more ids in `point_ids` don't exist                                                                  |
| `422` | `Not points of interest: [<ids>]`              | One or more points are hikers' own points                                                                   |

#### `POST /hike/popular/copy` errors

| Code  | Message                                            | When                                                                                                                     |
|-------|----------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------|
| `401` | `Not authenticated`                                | No cookie or token in the request                                                                                        |
| `401` | `Invalid or expired token`                         | The cookie or token is not valid                                                                                         |
| `403` | `Not enough permissions`                           | The user is not a `Hiker`                                                                                                |
| `422` | Automatic                                          | A field is missing or invalid, `expected_arrival` is not after `start_time`, or there are more members than `party_size` |
| `404` | `Popular hike not found`                           | `hike_id` is not a popular hike                                                                                          |
| `422` | `The hike must be registered before its departure` | `start_time` is not in the future                                                                                        |
| `409` | `The hike overlaps with another hike of yours`     | The hiker has another hike, not arrived yet, in the same time                                                            |

#### `GET /hike/active` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |

#### `GET /hike/overdue` errors

| Code  | Message                    | When                                        |
|-------|----------------------------|---------------------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request           |
| `401` | `Invalid or expired token` | The cookie or token is not valid            |
| `403` | `Not enough permissions`   | The user is not an `Employee` or a `Warden` |

#### `POST /hike/{hike_id}/overdue/ack` errors

| Code  | Message                                 | When                                        |
|-------|-----------------------------------------|---------------------------------------------|
| `401` | `Not authenticated`                     | No cookie or token in the request           |
| `401` | `Invalid or expired token`              | The cookie or token is not valid            |
| `403` | `Not enough permissions`                | The user is not an `Employee` or a `Warden` |
| `422` | Automatic                               | `hike_id` is not an integer                 |
| `404` | `No overdue notification for this hike` | The hike doesn't exist or has no alerts     |

#### `GET /point` errors

| Code  | Message                    | When                              |
|-------|----------------------------|-----------------------------------|
| `401` | `Not authenticated`        | No cookie or token in the request |
| `401` | `Invalid or expired token` | The cookie or token is not valid  |

#### `POST /point` errors

| Code  | Message                                             | When                                                       |
|-------|-----------------------------------------------------|------------------------------------------------------------|
| `401` | `Not authenticated`                                 | No cookie or token in the request                          |
| `401` | `Invalid or expired token`                          | The cookie or token is not valid                           |
| `403` | `Not enough permissions`                            | The user is not an `Employee` or a `Warden`                |
| `422` | Automatic                                           | `name` is missing or blank                                 |
| `409` | `A point of interest with this name already exists` | Another point of interest has that name, ignoring the case |

#### `POST /point/custom` errors

| Code  | Message                                                                | When                                                 |
|-------|------------------------------------------------------------------------|------------------------------------------------------|
| `401` | `Not authenticated`                                                    | No cookie or token in the request                    |
| `401` | `Invalid or expired token`                                             | The cookie or token is not valid                     |
| `403` | `Not enough permissions`                                               | The user is not a `Hiker`                            |
| `422` | Automatic                                                              | `name` is missing or blank                           |
| `409` | `A point of interest with this name already exists: choose it instead` | A point of interest has that name, ignoring the case |

[Back to top](#mountain-hut)



## Notification Service
The notification is provided by an external library (already prensent in the requirements.txt), the usage can be split according to the enviroments varibale passed:
- Development usage: Uses a fake mail client that runs through docker. It allows the testing to be automated! Not really usefull for demo or prod-
- Real Usage: Used in prod and demo, this system rely on a real stmp service, for this project it was decided to use Gmail, here are the list of thing to set up!

|Env_variable| default value|description|
|--|--|--|
|SMTP_HOST| smtp.gmail.com | This is the endpoint of the smtp server that is used to send notification email|
|SMTP_PORT| 587 | this is the port that also enable the TLS|
|SMTP_USERNAME| mountainhut14@gmail.com | Username to login in the stmp service|
|SMTP_PASSWORD| (not given here)| `not given`|
|EMAIL_FROM| Mountain Hut <mountainhut14@gmail.com> | the sender name|
