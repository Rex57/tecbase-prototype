# Set up and use the Kitchen Display

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This guide is for a bar or restaurant: for the manager who sets up the kitchen, the cook and the barman at the screen, and the waiter at the till. The Kitchen Display shows the dishes of a till on a screen in the kitchen or at the bar. It needs no printer (confirmed: test TestKitchen1440.test_order_of_the_till). The rules behind these steps are in the [functional specification](../reference/tecbase-fsd.md#kitchen-display).

## Switch it on

Step 2 needs a user with Settings rights who is also a manager of the Point of Sale, for example the owner: no other user can open that page (inferred: read in Odoo 20's source, which is not in this repo). A manager of the Point of Sale can do the other steps, and set the stations.

1. Close the register of the till. Odoo locks the switch of step 2 while the register is open (inferred: read in Odoo 20's source, which is not in this repo).
2. Open **Settings**, then **Point of Sale**. Choose the till at the top, tick **Is a Bar/Restaurant**, and click **Save**. The Apps home then shows **Kitchen Display** (confirmed: test TestKitchenApp.test_till_set_to_restaurant_and_back).
3. Give each dish and each drink a category: open the product, then the tab **Point of Sale**, then **Category**. A product with no category goes to no station (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:36-43).

## Set the stations

1. Open **Kitchen Display**, then **Configuration**, then **Stations** (confirmed: addons/tecbase_kitchen/views/kitchen_menus.xml:16-17). Two stations are there: **Kitchen** takes each category that no other station has, and **Bar** has no category yet (confirmed: addons/tecbase_kitchen/data/kitchen_stations.xml:5-10).
2. Open **Bar** and choose the categories of the drinks. Until you do this, the drinks go to Kitchen too.
3. Set **Late after (minutes)** of each station. It is 15 at the start (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:16).
4. When the Business has more than one restaurant till, choose the **Tills** of each station. A station with no till chosen takes the dishes of every restaurant till (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:13).
5. Reload the page of each open till. An open till shows **Order** for a new category only after this (confirmed: test TestKitchenStations.test_a_till_that_is_open_during_the_change).

## Give a cook access

1. In **Settings**, invite a user for the kitchen. The invitation is an email, so [set up the email](set-up-email.md) first.
2. Open the user, then the tab **Access Rights**. Odoo gives each new user the role **User** at **Point of Sale** (inferred: read in Odoo 20's source, which is not in this repo). Clear that line first, and the line of each other app. Then choose **Kitchen**, at **Kitchen Display**. This user sees no till and no price (confirmed: test TestKitchenApp.test_who_sees_the_app; test TestKitchenActions.test_the_board_holds_no_private_data). Each user of the Point of Sale has this right already (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:9-15).
3. On the screen in the kitchen, log in as this user and open **Kitchen Display**. Choose the station at the top. After each reload the board shows **All stations**, so choose the station again (confirmed: addons/tecbase_kitchen/static/src/board/board.js:27).
4. Click **Turn on the sound** when this button shows. A browser can refuse a sound before the first tap (confirmed: addons/tecbase_kitchen/static/src/board/board.xml:14).

## At the screen of the kitchen

| You see or press | What it means |
|---|---|
| A tap on a dish | The dish is done. A second tap takes the mark off (confirmed: addons/tecbase_kitchen/static/src/board/board.js:132-134). When the last dish is done, the ticket goes to **Ready to serve** (confirmed: test TestKitchenActions.test_tap_the_dishes) |
| **All done** | Each dish of the ticket is done |
| **Served** | The waiter took the dishes. The column **Served** keeps the last 6 tickets (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:10) |
| **Recall** | The ticket goes back to **To prepare**, with no dish done |
| A red ticket | It waits as long as the late time of the station, or longer |
| **Wait** | A later course. It starts when the waiter fires it (confirmed: test TestKitchenCourses.test_fire) |
| **Changed** | A note is new or different. Read it: the mark goes when you tap the dish or press **All done** (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:193-197) |
| **Cancelled** | Do not make this dish. When every dish of a ticket is cancelled, press **All done**: the ticket goes away (confirmed: addons/tecbase_kitchen/models/kitchen_ticket.py:167, 189-191) |

**Tickets**, in the menu, lists every ticket with its times. A tap on a row opens nothing.

## At the till

1. Add the dishes to the table and press **Order**. On a phone, the button says **Send** (inferred: read in Odoo 20's source, which is not in this repo). The food shows at Kitchen and the drinks at Bar.
2. For a later course, press **Course** before you add the dishes of each course, then press **Order**. When the guests are ready, open the table, tap **Course 2** and press **Fire Course 2** (confirmed: test TestKitchenOrder.test_courses).
3. Look at the table on the floor plan: **Cooking**, then the minutes in red when a ticket is late, or **Ready** when a part is ready (confirmed: test TestKitchenOrder.test_late_and_ready_on_the_floor_plan).
4. Take the payment at any time. The kitchen does not block it (confirmed: test TestKitchenOrder.test_payment_after_order).

A kitchen printer works beside the screen. When it does not answer, the till shows **Printing failed**, and the dishes are on the screen already (confirmed: test TestKitchenOrder.test_window_of_a_failed_print). Press **Retry** to print the paper again, or **Continue** to go on without it. After **Continue**, open the table again and press **Reprint**: it prints the last paper of the order (confirmed: test TestKitchenOrder.test_reprint_after_a_failed_print). When you merged the table into another one meanwhile, the paper shows the number of the new table (confirmed: test TestKitchenOrder.test_merge_while_the_printer_does_not_answer_then_retry).

## When something is not right

| What you see | What to do |
|---|---|
| The Apps home has no Kitchen Display | Tick **Is a Bar/Restaurant** on a till, and check that **Point of Sale app** is on in **Settings**, **TecBase apps** (confirmed: test TestAppSwitches.test_pos_off_takes_the_kitchen_display_along). The user needs the right **Kitchen** too |
| Bar shows no ticket | Give Bar the categories of the drinks |
| A dish shows at no station | Give the product a category |
| The till shows no **Order** for a dish | Give the product a category that a station takes, then reload the page of the till |
| "No connection. The tickets can be old." | Check the network of the screen. The tickets come back by themselves (confirmed: test TestKitchenLive.test_no_connection) |
| No sound | Check that **Sound** is **On**, press **Turn on the sound**, and check the volume of the device |
| "... has tickets, so it cannot be deleted." | Archive the station: it then takes no new ticket (confirmed: addons/tecbase_kitchen/models/kitchen_station.py:24) |

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Update a Business](update-a-business.md)
- [Functional specification](../reference/tecbase-fsd.md#kitchen-display)
