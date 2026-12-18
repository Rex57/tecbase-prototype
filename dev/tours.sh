# Which screen and till tours the proof of one commit runs (run 7 D15, the owner said yes). Sourced by dev/test.sh --commit;
# checked by dev/tours.test.sh (no container). The lists name what may be skipped, never what must run: a file or a test
# class that is not here always runs every tour. Test classes: addons/tecbase/tests/test_screens.py, test_till.py and test_profile.py.
TOUR_AREAS="crm sales purchase pos inventory invoicing expenses settings contacts employees till"

tour_classes() { # the test classes of one area's tours; cross is the cross-app tour, which every commit runs
    case "$1" in
        crm) echo TestCrmScreens1440 TestCrmScreens390 TestCrmLists ;;
        sales) echo TestSalesScreens1440 TestSalesScreens390 TestSalesLists ;;
        purchase) echo TestPurchaseScreens1440 TestPurchaseScreens390 TestPurchaseLists ;;
        pos) echo TestPosScreens1440 TestPosScreens390 TestPosLists ;;
        inventory) echo TestInventoryScreens1440 TestInventoryScreens390 TestInventoryLists TestOverviewStar ;;
        invoicing) echo TestInvoicingScreens1440 TestInvoicingScreens390 TestInvoicingLists ;;
        expenses) echo TestExpenseScreens1440 TestExpenseScreens390 TestExpenseLists ;;
        settings) echo TestSettingsScreens1440 TestSettingsScreens390 TestSettingsDebugScreens1440 TestSettingsDebugScreens390 TestProfileScreens1440 TestProfileScreens390 ;;
        contacts) echo TestContactsScreens1440 TestContactsScreens390 TestContactsLists ;;
        employees) echo TestEmployeesScreens1440 TestEmployeesScreens390 TestEmployeesLists ;;
        till) echo TestShopTill1440 TestShopTill390 TestRestaurantTill1440 TestRestaurantTill390 TestCustomerDisplay TestTillSwitch TestTillNoDiscard TestTillFlow ;;
        cross) echo TestCrossAppScreens1440 TestCrossAppScreens390 ;;
    esac
}

tour_area_of() { # one file (path from the repository root): an area, none (no tour can change) or all (every tour runs)
    case "$1" in
        addons/tecbase/static/tests/tours/chatter_tour.js | addons/tecbase/static/tests/tours/phone_tour.js) echo crm ;;
        addons/tecbase/static/tests/tours/sales_flow_tour.js | addons/tecbase/tests/test_sales_flow.py) echo sales ;;
        addons/tecbase/static/tests/tours/purchase_expense_flow_tour.js | addons/tecbase/tests/test_purchase_expense_flow.py) echo purchase ;;
        addons/tecbase/views/stock_views.xml | addons/tecbase/static/tests/tours/overview_star_tour.js) echo inventory ;;
        addons/tecbase/static/src/pos/* | addons/tecbase_theme/static/src/pos/* | addons/tecbase/views/pos_templates.xml) echo till ;;
        addons/tecbase_theme/static/src/scss/pos.scss | addons/tecbase_theme/static/src/scss/pos.dark.scss) echo till ;;
        addons/tecbase_theme/static/src/scss/till*.scss | addons/tecbase/static/tests/till* | addons/tecbase/static/tests/tours/till_*) echo till ;;
        addons/tecbase/tests/test_till.py) echo till ;;
        docs/* | *.md) echo none ;;
        *) echo all ;; # a shared file (a global style, a manifest, a helper, tours/screens_tour.js), dev/, or a file no list names
    esac
}

tour_areas() { # the files of a commit: the areas whose tours run (in TOUR_AREAS order), none, or all
    local f a seen=" " out=""
    for f; do
        a="$(tour_area_of "$f")"
        [ "$a" != all ] || { echo all; return; }
        seen="$seen$a "
    done
    for a in $TOUR_AREAS; do
        case "$seen" in *" $a "*) out="$out${out:+ }$a" ;; esac
    done
    echo "${out:-none}"
}

tour_skip_tags() { # $1: all, none or the areas that run: the --test-tags exclusions (each with a leading comma) of the others
    local a c out=""
    for a in $TOUR_AREAS; do
        case " $1 " in *" $a "* | " all ") continue ;; esac
        for c in $(tour_classes "$a"); do out="$out,-/tecbase:$c"; done
    done
    echo "$out"
}

tour_light_tags() { # the second pass: each screen and till tour once, at 1440 in Light (the phone tours, the Dark tests and the measurement of the lists wait for pass 1)
    local a c out=""
    for a in $TOUR_AREAS cross; do
        for c in $(tour_classes "$a"); do
            case "$c" in
                *390 | *Lists) out="$out,-/tecbase:$c" ;;
                *Screens1440 | *Till1440 | TestCustomerDisplay) out="$out,-/tecbase:$c.test_dark" ;;
            esac
        done
    done
    echo "$out"
}

# The GitHub run is split into parts (run 7 D21): dev/test.sh --part <name>. The pass-1 parts a to g name their classes
# (balanced by the times of the GitHub runs; a bare name is a class of tecbase, module:Class one of another module); rest is
# everything else of the three modules by exclusion, so a new test class runs there by itself. Checked by dev/parts.test.sh.
part_names() { echo "a b c d e f g rest"; } # the pass-1 parts

part_classes() { # the test classes that a pass-1 part names
    case "$1" in
        a) echo TestShopTill1440 TestShopTill390 TestRestaurantTill1440 TestRestaurantTill390 TestTillSwitch TestCustomerDisplay \
            TestExpenses TestPosScreens1440 TestExpenseScreens1440 TestExpenseScreens390 ;; # run 8 D22: about 2 min out of rest; run 8b T-5: the Point of Sale and Expenses tours out of b and e (a was 6.1 min, b 10.1, e 10.0)
        b) echo TestInventoryScreens1440 TestInventoryScreens390 TestSalesScreens1440 TestSalesScreens390 TestOverviewStar \
            TestFigureCards TestInvoicingDashboard TestExpenseCards TestAppsHomeTour tecbase_form_dialog:TestPopupWide ;; # run 8 N10: 109 s out of rest, the longest part of both passes
        c) echo TestPosScreens390 TestCrmScreens1440 TestCrmScreens390 TestPurchaseScreens1440 TestPurchaseScreens390 \
            TestCrossAppScreens1440 TestCrossAppScreens390 TestPhoneScreens TestTabletScreens TestChatterRow TestTillNoDiscard \
            tecbase_form_dialog:TestPopup ;; # c was the lightest part (6.6 min against 7.5 and 8.5); TestPopup is about 2.5 min
        d) echo TestPrototypeValues TestCrmLists TestSalesLists TestPurchaseLists TestPosLists TestInventoryLists \
            TestInvoicingLists TestExpenseLists TestContactsLists TestEmployeesLists ;; # the value table and the measurement of the lists: a ticket of run 8 adds its *Lists class here
        e) echo TestInvoicingScreens1440 TestInvoicingScreens390 TestSettingsScreens1440 TestSettingsScreens390 \
            TestSettingsDebugScreens1440 TestSettingsDebugScreens390 TestContactsScreens1440 TestContactsScreens390 TestProfileScreens1440 TestProfileScreens390 \
            TestEmployeesScreens1440 TestEmployeesScreens390 ;; # run 8 N3: a ticket adds its screen tours here
        f) echo TestClickAdmin TestClickDemo ;; # run 9 T-1, T-3: Odoo's click test as admin (13 root apps, 4.2 min on the Mac) and the demo user (6 apps, 0.4 min)
        g) echo TestClickAdminDark TestClickDemoDark ;; # run 9 T-2, T-3: the same in Dark, parts of their own: two admin click classes would not end within the slowest part
    esac
}

part_tag() { case "$1" in *:*) echo "/${1%%:*}:${1#*:}" ;; *) echo "/tecbase:$1" ;; esac; } # a class of part_classes as a test tag

part_tags() { # $1: a pass-1 part, $2: the tags of the whole pass 1: the --test-tags of that part
    local p c out=""
    if [ "$1" != rest ]; then
        for c in $(part_classes "$1"); do out="${out:+$out,}$(part_tag "$c")"; done
    else
        out="$2"
        for p in $(part_names); do
            [ "$p" = rest ] || for c in $(part_classes "$p"); do out="$out,-$(part_tag "$c")"; done
        done
    fi
    echo "$out"
}

# The second pass in six parts (run 8 T-1, N2; upc since run 8b T-5, upd and upe since run 9 T-1 and T-2); each runs the upgrade steps first. upa to upe are the classes
# that the pass-1 parts name, uprest every other test, by exclusion (it also ends with the uninstall of tecbase_form_dialog and the
# rollback test). At 1bd8f3c, with three parts: upa (b and c) 12.4 min, uprest 11.3, upb (a, d and e) 10.7: about 7 min of each is the
# install and the upgrade steps, so three parts could not all stay under 11 min.
up_part_names() { echo "upa upb upc upd upe uprest"; }
up_part_tags() { # $1: a part of the second pass, $2: the tags of the whole pass
    case "$1" in
        upa) part_tags b "$2" ;;
        upb) echo "$(part_tags a "$2"),$(part_tags e "$2")" ;;
        upc) echo "$(part_tags c "$2"),$(part_tags d "$2")" ;;
        upd) part_tags f "$2" ;;
        upe) part_tags g "$2" ;;
        uprest) part_tags rest "$2" ;;
    esac
}

# The run of the close on GitHub (run 7 D21), `dev/test.sh --all --part <part>`: both passes stay in full, each in parts. 1a to 1c and 1rest are
# the first pass; 2a to 2d and 2rest install, run the steps between the passes, and are the second pass (2rest also ends with the
# uninstall of tecbase_form_dialog and the rollback test). A part with a list names classes as module:Class (times: the first close
# run on GitHub); a part named *rest is its pass minus the other parts' classes, by exclusion, so a new class runs there by itself.
full_part_names() { echo "1a 1b 1c 1rest 2a 2b 2c 2d 2rest"; }

full_part_classes() {
    case "$1" in
        1a) echo tecbase_form_dialog:TestPopup tecbase:TestShopTill1440 tecbase:TestInventoryScreens1440 tecbase:TestTillSwitch \
            tecbase:TestInventoryScreens390 tecbase:TestRestaurantTill1440 tecbase:TestShopTill390 tecbase:TestSalesScreens1440 \
            tecbase:TestRestaurantTill390 \
            tecbase:TestCrmLists tecbase:TestSalesLists tecbase:TestPurchaseLists tecbase:TestPosLists tecbase:TestInventoryLists tecbase:TestInvoicingLists tecbase:TestExpenseLists tecbase:TestContactsLists tecbase:TestEmployeesLists ;;
        2a) echo tecbase_form_dialog:TestPopup tecbase:TestShopTill1440 tecbase:TestInventoryScreens1440 tecbase:TestTillSwitch \
            tecbase:TestInventoryScreens390 \
            tecbase:TestCrmLists tecbase:TestSalesLists tecbase:TestPurchaseLists tecbase:TestPosLists tecbase:TestInventoryLists tecbase:TestInvoicingLists tecbase:TestExpenseLists tecbase:TestContactsLists tecbase:TestEmployeesLists ;;
        2b) echo tecbase:TestShopTill390 tecbase:TestRestaurantTill1440 tecbase:TestSalesScreens1440 tecbase:TestSalesScreens390 \
            tecbase:TestRestaurantTill390 tecbase:TestPosScreens1440 tecbase:TestPosScreens390 tecbase:TestCustomerDisplay ;;
        1b | 2c) echo tecbase:TestClickAdmin tecbase:TestClickDemo ;; # run 9 T-1, T-3: Odoo's click test, a part of its own in each pass
        1c | 2d) echo tecbase:TestClickAdminDark tecbase:TestClickDemoDark ;; # run 9 T-2, T-3: the same in Dark
    esac
}

full_part_tags() { # $1: a part of --all, $2: the tags of the whole pass: the --test-tags of that part
    local p c out=""
    case "$1" in
        *rest)
            out="$2"
            for p in $(full_part_names); do
                [ "${p:0:1}" = "${1:0:1}" ] && [ "$p" != "$1" ] || continue
                for c in $(full_part_classes "$p"); do out="$out,-/${c%%:*}:${c#*:}"; done
            done ;;
        *) for c in $(full_part_classes "$1"); do out="${out:+$out,}/${c%%:*}:${c#*:}"; done ;;
    esac
    echo "$out"
}

# Odoo's own till tests in parts (dev/odoo-till-tests.sh --part): a and b name a class of its tags; rest is every other test of
# those tags, by exclusion. Each part must run at least till_part_min tests; the minima add up to the run's TESTS.
till_part_names() { echo "a b rest"; }
till_part_tag() { case "$1" in a) echo /point_of_sale:TestUi ;; b) echo /point_of_sale:MobileTestUi ;; esac; }
till_part_min() { case "$1" in a) echo 67 ;; b) echo 66 ;; rest) echo 41 ;; esac; }
till_part_tags() { # $1: a part, $2: the tags of the whole run
    case "$1" in rest) echo "$2,-$(till_part_tag a),-$(till_part_tag b)" ;; *) till_part_tag "$1" ;; esac
}

# The tests that passed only alone (dev/test.sh rerun_alone), from the logs of the parts under $1, for the summary of the GitHub run.
rerun_lines() { grep -rhE '^[0-9:]+ RERUN ' "$1" --include=test.log | sed -E 's/^[0-9:]+ /- /' | grep . || echo "reruns: none"; }
