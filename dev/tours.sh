# Which screen and till tours the proof of one commit runs (run 7 D15, the owner said yes). Sourced by dev/test.sh --commit;
# checked by dev/tours.test.sh (no container). The lists name what may be skipped, never what must run: a file or a test
# class that is not here always runs every tour. Test classes: addons/tecbase/tests/test_screens.py and test_till.py.
TOUR_AREAS="crm sales purchase pos inventory till"

tour_classes() { # the test classes of one area's tours; cross is the cross-app tour, which every commit runs
    case "$1" in
        crm) echo TestCrmScreens1440 TestCrmScreens390 ;;
        sales) echo TestSalesScreens1440 TestSalesScreens390 ;;
        purchase) echo TestPurchaseScreens1440 TestPurchaseScreens390 ;;
        pos) echo TestPosScreens1440 TestPosScreens390 ;;
        inventory) echo TestInventoryScreens1440 TestInventoryScreens390 TestOverviewStar ;;
        till) echo TestShopTill1440 TestShopTill390 TestRestaurantTill1440 TestRestaurantTill390 TestCustomerDisplay TestTillSwitch TestTillNoDiscard ;;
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

tour_light_tags() { # the second pass: each screen and till tour once, at 1440 in Light (the phone tours and the Dark tests wait for pass 1)
    local a c out=""
    for a in $TOUR_AREAS cross; do
        for c in $(tour_classes "$a"); do
            case "$c" in
                *390) out="$out,-/tecbase:$c" ;;
                *Screens1440 | *Till1440 | TestCustomerDisplay) out="$out,-/tecbase:$c.test_dark" ;;
            esac
        done
    done
    echo "$out"
}

# The GitHub run is split into parts (run 7 D21): dev/test.sh --part <name>. The pass-1 parts a, b and c name their classes
# (balanced by the times of the first GitHub run); rest is everything else by exclusion, so a new test class runs there by
# itself. The part up (no list) runs the upgrade steps and the second pass. Checked by dev/parts.test.sh.
part_names() { echo "a b c rest"; } # the pass-1 parts

part_classes() { # the test classes of tecbase that a pass-1 part names
    case "$1" in
        a) echo TestShopTill1440 TestShopTill390 TestRestaurantTill1440 TestRestaurantTill390 TestTillSwitch TestCustomerDisplay ;;
        b) echo TestInventoryScreens1440 TestInventoryScreens390 TestSalesScreens1440 TestSalesScreens390 TestPosScreens1440 TestOverviewStar ;;
        c) echo TestPosScreens390 TestCrmScreens1440 TestCrmScreens390 TestPurchaseScreens1440 TestPurchaseScreens390 \
            TestCrossAppScreens1440 TestCrossAppScreens390 TestPhoneScreens TestTabletScreens TestChatterRow TestTillNoDiscard ;;
    esac
}

part_tags() { # $1: a pass-1 part, $2: the tags of the whole pass 1: the --test-tags of that part
    local p c out=""
    if [ "$1" != rest ]; then
        for c in $(part_classes "$1"); do out="${out:+$out,}/tecbase:$c"; done
    else
        out="$2"
        for p in $(part_names); do
            [ "$p" = rest ] || for c in $(part_classes "$p"); do out="$out,-/tecbase:$c"; done
        done
    fi
    echo "$out"
}
