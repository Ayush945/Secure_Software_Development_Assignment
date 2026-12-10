# Ticketing API

This is the API your application has to provide. During marking, a test suite calls every endpoint below and checks the responses, so the paths, field names and status codes need to match this page exactly.

How you build it is up to you. Storage, password hashing, input validation and the format of the login token are all your choice. The routes are already declared in `main.py`, and each one returns `501 Not Implemented` until you fill it in.

## Contents

- [Instructions](#instructions)
  - [Required setup functions](#required-setup-functions)
  - [Login tokens](#login-tokens)
  - [Error responses](#error-responses)
  - [Event and ticket formats](#event-and-ticket-formats)
- [Required endpoints](#required-endpoints)
  - [Accounts](#accounts)
  - [Events](#events)
  - [Tickets](#tickets)

## Instructions

These rules apply to the whole application, not to a single endpoint. They cover the functions the tests call to start your app, how login tokens are sent, how errors are returned, and the format of events and tickets.

### Required setup functions

The tests don't start a server. They import `main.py` and call two functions, so both need to work before any test can pass.

**`create_app(database_url="sqlite:///tickets.db")`** builds your Flask app. Its only argument, `database_url`, tells it which database file to use.

While you develop, running `python main.py` uses the default file, `tickets.db`, so nothing changes for you. During marking, every test passes a different, empty file instead. For this to work, your code must open the database using `database_url`, rather than having a file name such as `tickets.db` written directly into the connection code.

Because each test starts with an empty file, `create_app` must also create the tables your app needs if they don't exist yet. With SQLAlchemy, for example, `Base.metadata.create_all(engine)` does this.

**`create_organizer(app, username, email, password)`** creates an organizer account. There is no API endpoint for this. Anyone could make themselves an organizer if registration allowed it.

### Login tokens

Log in with [`POST /login`](#log-in) to get a token, then send it with every request that needs a logged in user.

```http
Authorization: Bearer <token>
```

A missing, invalid or logged out token gets `401 Unauthorized`.

### Error responses

Every error response has a JSON body with a short message.

```json
{"error": "Event is sold out"}
```

| Status | Meaning |
|---|---|
| `400 Bad Request` | A required field is missing, has the wrong type, or has an invalid value. |
| `401 Unauthorized` | The token is missing or not valid, or the login details are wrong. |
| `403 Forbidden` | The user is logged in but isn't allowed to do this. |
| `404 Not Found` | The event or ticket doesn't exist, or this user can't see it. |
| `409 Conflict` | The request clashes with existing data, such as a username that is taken or an event that is sold out. |

Requests and responses use JSON. Dates use ISO 8601, for example `2027-03-01T19:30:00`. Ids are whole numbers. Passwords and password hashes never appear in a response.

### Event and ticket formats

#### The event object

```json
{
  "id": 1,
  "title": "Jazz Night",
  "description": "Live jazz in the Great Hall",
  "date": "2027-03-01T19:30:00",
  "location": "Great Hall",
  "seating_capacity": 100,
  "seats_left": 100,
  "price": 12.5,
  "published": false,
  "organizer": "olivia"
}
```

| Field | Type | Description |
|---|---|---|
| `id` | integer | Unique id of the event. |
| `title` | string | Name of the event. |
| `description` | string | Longer description, used by search. |
| `date` | string | Start date and time, ISO 8601. |
| `location` | string | Where the event takes place. |
| `seating_capacity` | integer | Total number of seats. |
| `seats_left` | integer | Seats still available. Never below zero. |
| `price` | number | Full ticket price. |
| `published` | boolean | Whether attendees can see and buy it. |
| `organizer` | string | Username of the organizer who created it. |

#### The ticket object

```json
{
  "id": 7,
  "event_id": 1,
  "owner": "alice",
  "price_paid": 11.25,
  "purchased_at": "2026-11-18T22:15:03"
}
```

| Field | Type | Description |
|---|---|---|
| `id` | integer | Unique id of the ticket. |
| `event_id` | integer | Id of the event the ticket is for. |
| `owner` | string | Username of the current owner. Changes when the ticket is transferred. |
| `price_paid` | number | What the buyer paid, after any discount. |
| `purchased_at` | string | When the ticket was bought, ISO 8601. |

## Required endpoints

Your app must provide every endpoint listed here. The table gives an overview, and the sections after it describe each endpoint in detail, grouped into accounts, events and tickets.

| Method | Path | Who can call it |
|---|---|---|
| `POST` | [`/register`](#register) | Anyone |
| `POST` | [`/login`](#log-in) | Anyone |
| `POST` | [`/logout`](#log-out) | Any logged in user |
| `POST` | [`/events`](#create-an-event) | Organizers |
| `POST` | [`/events/<event_id>/publish`](#publish-an-event) | Organizer who created the event |
| `POST` | [`/events/<event_id>/promo-codes`](#add-a-promo-code) | Organizer who created the event |
| `GET` | [`/events`](#list-events) | Anyone |
| `GET` | [`/events/<event_id>`](#get-an-event) | Anyone |
| `POST` | [`/events/<event_id>/purchase`](#buy-a-ticket) | Attendees |
| `GET` | [`/tickets`](#list-tickets) | Any logged in user |
| `GET` | [`/tickets/<ticket_id>`](#get-a-ticket) | Owner of the ticket |
| `POST` | [`/tickets/<ticket_id>/transfer`](#transfer-a-ticket) | Owner of the ticket |

### Accounts

#### Register

`POST /register`

Creates an attendee account. Registration always creates an attendee. Any other field in the body, such as `role`, is ignored.

| Field | Type | Required | Description |
|---|---|---|---|
| `username` | string | Yes | Must not be taken. |
| `email` | string | Yes | A valid email address that is not taken. |
| `password` | string | Yes | The account password. |

```json
{"username": "alice", "email": "alice@example.com", "password": "a long password"}
```

**Response** `201 Created`

```json
{"username": "alice", "email": "alice@example.com"}
```

| Status | When |
|---|---|
| `400` | A field is missing or the email isn't valid. |
| `409` | The username or email is already registered. |

#### Log in

`POST /login`

Checks a username and password and returns a token. Attendees and organizers log in the same way.

| Field | Type | Required | Description |
|---|---|---|---|
| `username` | string | Yes | |
| `password` | string | Yes | |

**Response** `200 OK`

```json
{"token": "q8Vb3kT0rN..."}
```

| Status | When |
|---|---|
| `401` | The username or password is wrong. |

#### Log out

`POST /logout` · login required

Ends the session. Once logged out, the token gets `401` on every endpoint.

**Response** `204 No Content`

### Events

#### Create an event

`POST /events` · organizers only

Creates a new event. New events start unpublished, so attendees can't see them yet.

| Field | Type | Required | Description |
|---|---|---|---|
| `title` | string | Yes | |
| `description` | string | Yes | |
| `date` | string | Yes | ISO 8601 date and time. |
| `location` | string | Yes | |
| `seating_capacity` | integer | Yes | Must be greater than zero. |
| `price` | number | Yes | Must not be negative. |

```json
{
  "title": "Jazz Night",
  "description": "Live jazz in the Great Hall",
  "date": "2027-03-01T19:30:00",
  "location": "Great Hall",
  "seating_capacity": 100,
  "price": 12.50
}
```

**Response** `201 Created` with the [event object](#the-event-object).

| Status | When |
|---|---|
| `400` | A field is missing or invalid. |
| `403` | The user isn't an organizer. |

#### Publish an event

`POST /events/<event_id>/publish` · organizer who created the event

Makes the event visible to attendees. No request body.

**Response** `200 OK` with the [event object](#the-event-object), now with `"published": true`.

| Status | When |
|---|---|
| `403` | The user didn't create this event. |
| `404` | The event doesn't exist. |

#### Add a promo code

`POST /events/<event_id>/promo-codes` · organizer who created the event

Adds a discount code to the event. A code can be used any number of times.

| Field | Type | Required | Description |
|---|---|---|---|
| `code` | string | Yes | The code attendees enter, for example `STUDENT10`. |
| `discount_percent` | integer | Yes | From 1 to 100. |

**Response** `201 Created`

```json
{"code": "STUDENT10", "discount_percent": 10}
```

| Status | When |
|---|---|
| `400` | A field is missing, or `discount_percent` is out of range. |
| `403` | The user didn't create this event. |
| `404` | The event doesn't exist. |
| `409` | The event already has this code. |

#### List events

`GET /events`

Lists published events that haven't happened yet. No login needed.

| Query parameter | Description |
|---|---|
| `search` | Optional. Keeps only events whose title or description contains this text, ignoring case. |

```http
GET /events?search=jazz
```

**Response** `200 OK` with a list of [event objects](#the-event-object). The list is empty if nothing matches.

#### Get an event

`GET /events/<event_id>`

Returns a single event. No login needed. Unpublished events are hidden from everyone except the organizer who created them, who sees them when sending their token.

**Response** `200 OK` with the [event object](#the-event-object).

| Status | When |
|---|---|
| `404` | The event doesn't exist, or it is unpublished and the user didn't create it. |

### Tickets

#### Buy a ticket

`POST /events/<event_id>/purchase` · attendees only

Buys one ticket for the event and takes one seat off `seats_left`. With a promo code, `price_paid` is the price less the discount, rounded to two decimal places.

| Field | Type | Required | Description |
|---|---|---|---|
| `promo_code` | string | No | A code added to this event. |

```json
{"promo_code": "STUDENT10"}
```

**Response** `201 Created` with the [ticket object](#the-ticket-object).

| Status | When |
|---|---|
| `400` | The promo code doesn't exist for this event. |
| `403` | The user is an organizer. |
| `404` | The event doesn't exist or isn't published. |
| `409` | There are no seats left. |

> **Note** Many attendees may buy the last seats at the same moment. `seats_left` must never go below zero, and no more tickets than seats may ever be sold.

#### List tickets

`GET /tickets` · login required

Lists the tickets the user owns right now. Tickets they have transferred away are not included.

**Response** `200 OK` with a list of [ticket objects](#the-ticket-object).

#### Get a ticket

`GET /tickets/<ticket_id>` · owner of the ticket

Returns a single ticket.

**Response** `200 OK` with the [ticket object](#the-ticket-object).

| Status | When |
|---|---|
| `403` or `404` | The ticket belongs to someone else, or doesn't exist. Either code is accepted. |

#### Transfer a ticket

`POST /tickets/<ticket_id>/transfer` · owner of the ticket

Gives the ticket to another attendee. Once transferred, the previous owner can no longer see or transfer it.

| Field | Type | Required | Description |
|---|---|---|---|
| `recipient` | string | Yes | Username or email of a registered attendee. |

```json
{"recipient": "bob@example.com"}
```

**Response** `200 OK` with the [ticket object](#the-ticket-object), showing the new owner.

| Status | When |
|---|---|
| `400` | The recipient isn't a registered attendee, or is the current owner. |
| `403` or `404` | The ticket belongs to someone else, or doesn't exist. Either code is accepted. |
