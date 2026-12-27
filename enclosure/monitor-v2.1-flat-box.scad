// Dryer power monitor V2.1: box from flat sheet (laser or router). Floor, 4 walls, screw-down lid.
// Inside: printed tray (monitor-v2.1-holder.scad, part "tray_only") and the board on six 10 mm M3 standoffs.
// X/Y = board seen from the component side, origin at its lower-left corner. Z = 0 at the floor's top face.
// Walls: tabs glued into the floor, finger joints glued at the corners. Lid: M3 screws into nuts in T-slots.
// 2D out: part = cut | engrave (nested, mm). Checks: check_panels | check_parts must come out empty.
use <monitor-v2.1-enclosure.scad>
use <monitor-v2.1-holder.scad>

part = "assembly";
T = 4.5;                 // MEASURE the sheet: nominal thickness is often off by 0.3 mm or more
$fn = 96;

x0 = -89; x1 = 164; y0 = -75; y1 = 120; hz = 60;        // inside
tray_dy = -35;                                          // tray moved down: 38+ mm to bend the cord at both ends
standoff = 10; top_z = standoff + 1.43;
gland_x = -42; gland_z = 30; gland_d = 25.5;            // M25 cord glands
usb = [129.2, top_z + 11 + 3.2, 26, 10];                // x, z, w, h
qwiic_y = [39.5, 28.2, 16.9];
board_holes = [[4, 5], [106, 113.5], [157, 5], [4, 114], [158, 114], [100, 23]];
tray_holes = [[-72, 14], [-14, 43], [-42, 83]];

n = 5; seg = hz/n;
tabs_x = [x0 + 40, (x0 + x1)/2, x1 - 40]; tabs_y = [y0 + 45, y1 - 45]; tab = 25;
lid_x = [x0 + 14, (x0 + x1)/2 + 20, x1 - 14]; lid_y = [y0 + 75, y1 - 75];
rim = 8; ear = 16;                                      // floor edge outside the walls; left/right it carries the mounting holes
mounts = [for (x = [x0 - T - ear/2 - 1, x1 + T + ear/2 + 1]) for (y = [y0 + 12, y1 - 12]) [x, y]];

module tslot(c) translate([c, hz]) { translate([-1.6, -13]) square([3.2, 14]); translate([-2.85, -9.2]) square([5.7, 2.7]); }

module wall_x(top) difference() {                       // front (top = false) and back; local x = X, local y = Z
    union() {
        translate([x0, 0]) square([x1 - x0, hz]);
        for (i = [0:2:n-1]) translate([x0 - T, i*seg]) square([x1 - x0 + 2*T, seg]);
        for (c = tabs_x) translate([c - tab/2, -T]) square([tab, T + 1]);
    }
    for (c = lid_x) tslot(c);
    translate([gland_x, gland_z]) circle(d = gland_d);
    if (top) translate([usb[0] - usb[2]/2, usb[1] - usb[3]/2]) offset(2) offset(-2) square([usb[2], usb[3]]);
}
module wall_y(right) difference() {                     // sides; local x = Y, local y = Z
    union() {
        translate([y0, 0]) square([y1 - y0, hz]);
        for (i = [1:2:n-1]) translate([y0 - T, i*seg]) square([y1 - y0 + 2*T, seg]);
        for (c = tabs_y) translate([c - tab/2, -T]) square([tab, T + 1]);
    }
    for (c = lid_y) tslot(c);
    if (right) for (y = qwiic_y) translate([y - 4.5, top_z + 1]) square(9);
}
module floor2d() difference() {
    offset(4) offset(-4) translate([x0 - T - ear - 2, y0 - T - rim]) square([x1 - x0 + 2*T + 2*ear + 4, y1 - y0 + 2*T + 2*rim]);
    for (c = tabs_x) for (y = [y0 - T, y1]) translate([c - tab/2, y]) square([tab, T]);
    for (c = tabs_y) for (x = [x0 - T, x1]) translate([x, c - tab/2]) square([T, tab]);
    for (h = board_holes) translate(h) circle(d = 3.4);
    for (h = tray_holes) translate([h[0], h[1] + tray_dy]) circle(d = 4.5);
    for (m = mounts) translate(m) circle(d = 5);
}
module lid2d() difference() {
    offset(4) offset(-4) translate([x0 - T - 2, y0 - T - 2]) square([x1 - x0 + 2*T + 4, y1 - y0 + 2*T + 4]);
    for (c = lid_x) for (y = [y0 - T/2, y1 + T/2]) translate([c, y]) circle(d = 3.4);
    for (c = lid_y) for (x = [x0 - T/2, x1 + T/2]) translate([x, c]) circle(d = 3.4);
}
module t(s, x, y, h) translate([x, y]) text(s, size = h, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
module lid_marks() {
    t("240V", -42, 60, 18); t("DISCONNECT", -42, 35, 8); t("BEFORE OPENING", -42, 22, 8);
    t("DRYER POWER", 82, 30, 12); t("NuVoxel  V2.1", 82, 12, 7);
    t("USB", usb[0], y1 - 8, 5); translate([x1 - 8, qwiic_y[1]]) rotate(90) t("QWIIC", 0, 0, 5);
}
module floor_marks() {
    t("MAINS", -42, y0 + 12, 7);
    for (h = [board_holes[0], board_holes[3]]) t("NYLON", h[0] + 18, h[1], 4);
}

module place(i) {                                       // nested on one sheet
    fw = x1 - x0 + 2*T + 2*ear + 4; fh = y1 - y0 + 2*T + 2*rim; wl = x1 - x0 + 2*T; wh = hz + T; g = 4;
    if (i == 0) translate([-(x0 - T - ear - 2), -(y0 - T - rim)]) children();
    if (i == 1) translate([fw + g - (x0 - T - 2), -(y0 - T - 2)]) children();
    if (i == 2) translate([-(x0 - T), fh + g + T]) children();
    if (i == 3) translate([wl + g - (x0 - T), fh + g + T]) children();
    if (i == 4) translate([-(y0 - T), fh + 2*g + wh + T]) children();
    if (i == 5) translate([y1 - y0 + 2*T + g - (y0 - T), fh + 2*g + wh + T]) children();
}
module sheet() { place(0) floor2d(); place(1) lid2d(); place(2) wall_x(false); place(3) wall_x(true); place(4) wall_y(false); place(5) wall_y(true); }

module p_floor() translate([0, 0, -T]) linear_extrude(T) floor2d();
module p_lid()   translate([0, 0, hz]) linear_extrude(T) lid2d();
module p_front() translate([0, y0, 0]) rotate([90, 0, 0]) linear_extrude(T) wall_x(false);
module p_back()  translate([0, y1 + T, 0]) rotate([90, 0, 0]) linear_extrude(T) wall_x(true);
module p_left()  translate([x0 - T, 0, 0]) rotate([90, 0, 90]) linear_extrude(T) wall_y(false);
module p_right() translate([x1, 0, 0]) rotate([90, 0, 90]) linear_extrude(T) wall_y(true);
module contents() {
    translate([0, 0, standoff - 7.4]) { board_ghost(); parts_ghost(); }
    translate([0, tray_dy, 0.01]) { color("lightsteelblue") tray(false); mains_all(); }
    color("white") for (h = board_holes) translate([h[0], h[1], 0.01]) cylinder(d = 5.5, h = standoff - 0.02, $fn = 6);
    color("dimgray") for (y = [y0 + 0.01, y1 - 8.01]) translate([gland_x, y, gland_z]) rotate([-90, 0, 0]) cylinder(d = 36, h = 8);
}

e = 0.01;                                               // the checks shave this off: faces that only touch don't count
module thin() { offset(delta = -e) children(); }
if (part == "cut") sheet();
else if (part == "engrave") { place(0) floor_marks(); place(1) lid_marks(); }
else if (part == "check_panels") {
    intersection() { translate([0, 0, -T - e]) linear_extrude(T) thin() floor2d(); union() { p_front(); p_back(); p_left(); p_right(); } }
    intersection() { translate([0, 0, e]) p_lid(); union() { p_front(); p_back(); p_left(); p_right(); } }
    intersection() {
        union() for (y = [y0, y1 + T]) translate([0, y - e, 0]) rotate([90, 0, 0]) linear_extrude(T - 2*e) thin() wall_x(false);
        union() { p_left(); p_right(); }
    }
}
else if (part == "check_parts") {
    intersection() { contents(); union() { p_floor(); p_front(); p_back(); p_left(); p_right(); p_lid(); } }
    intersection() { translate([0, tray_dy, 0.01]) tray(false); translate([0, 0, standoff - 7.4]) { board_ghost(); parts_ghost(); } }
}
else {
    color("lightblue", 0.35) { p_floor(); p_front(); p_back(); p_left(); p_right(); if (part == "closed") p_lid(); }
    contents();
}
echo(str("INSIDE ", x1 - x0, " x ", y1 - y0, " x ", hz, "  FLOOR ", x1 - x0 + 2*T + 2*ear + 4, " x ", y1 - y0 + 2*T + 2*rim));
