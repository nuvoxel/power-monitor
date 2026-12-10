// Dryer power monitor V1.2 enclosure: base + lid, 3D printed.
// Left: monitor-v1.2 PCB (140.5 x 94.7: dev kit + 2 PZEMs piggybacked with their mains/CT pins
//       in the board, mains column + CT terminals on the right edge facing the mains bay,
//       HLK-10M05 bottom right, sensor headers along the bottom edge).
// Right: mains bay. Cord in (top gland) -> 4x WAGO 221-613 (L1, L2, N, G: in / out / tap)
//        -> L1 through CT1, L2 through CT2 -> cord out (bottom gland).
//        L1/L2/N taps -> board J9 (fused on the board -> PZEMs + HLK); CT leads -> J16 / J17.
//
// Coordinates: X/Y = board coords, origin at the main board's lower-left corner
// (KiCad x - 100.0, 194.2 - KiCad y); Z = up from the base's outside bottom.
// Render: openscad -D 'part="base"' -o monitor-v1-base.stl monitor-v1-enclosure.scad   (base | lid | assembly)
//
// MEASURE AND CHECK BEFORE PRINTING: everything in the "measure" block.

part = "assembly";
$fn = 64;

// ---------------- measure ----------------
ct_od      = 33;    // PZEM-004T-100A CT ring OD: measured 32.15, 33 allows for unit-to-unit variation
ct_w       = 15.5;  // CT ring thickness along the wire: measured 15.25, + allowance
ct_id      = 15;    // CT hole, measured ~15 (solid core: thread the 10 AWG conductor, ~5.3 mm, through first)
pzem_top   = 20;    // tallest part on the PZEM above its PCB
pzem_lift  = 11;    // our PCB top -> PZEM PCB bottom (socket + header plastic)
devkit_lift= 11;    // our PCB top -> dev kit PCB bottom
hlk_h      = 24;    // HLK-10M05 body height above our PCB
usb_w = 26; usb_h = 10;  // slot for the dev kit's USB-C plugs (straight cable through the wall)
usb_x = 16.2;
gland_hole = 25.5;  // M25 cable gland (cord OD 13-18 mm); M20 -> 20.5
mount_screw = 4.5;  // mounting ears
// WAGO 221-613 (3-conductor, 0.5-6 mm2 / 20-10 AWG): 22.9 W x 10.1 H x 21.1 D (wire entry on one 22.9 face)
wago_w = 22.9; wago_d = 21.1; wago_h = 10.1;

// ---------------- board (from monitor-v1.kicad_pcb) ----------------
bw = 140.5; bh = 94.7; bt = 1.5;                 // board
board_holes = [[19, 86.2], [5.7, 18.2], [70, 47.2], [131.5, 54.2], [81, 11.2]];  // H1-H5, M3 inserts (H4 = mains zone: nylon screw)
pzem_holes  = [for (y0 = [66.7, 34.7]) for (dx = [36, 104.62]) for (dy = [0, 25]) [dx, y0 + dy]];
ext_supports = [[136, 92], [136, 66]];            // plain posts under the mains terminals
sensor_x = [31, 75];                              // cable slot for J13/J12 (LIS3DH), J5/J7 (BME280), J6/J8 (1-Wire)

// ---------------- box ----------------
wall = 2.6; floor_t = 2.4; lid_t = 2.4;
boss_h = 5;
gap = 2;
ant = 7;                         // dev kit antenna past the board's top edge
mains_w = 60;                    // mains bay width (right of the board)

pcb_z   = floor_t + boss_h;
pzem_z  = pcb_z + bt + pzem_lift;
inner_h = ceil(max(pzem_z + 1.6 + pzem_top, pcb_z + bt + hlk_h) + 3 - floor_t);
H       = floor_t + inner_h;

ix0 = -gap; iy0 = -gap;
iy1 = bh + ant;
mx0 = bw + gap;                  // mains bay starts right of the board
mx1 = mx0 + mains_w;
L = mx1 - ix0 + 2*wall; Wd = iy1 - iy0 + 2*wall;
ox = ix0 - wall; oy = iy0 - wall;
r_corner = 6;
mcx = (mx0 + mx1)/2;

lug_r = 5.5;
lugs = [[ox, oy], [ox + L, oy], [ox, oy + Wd], [ox + L, oy + Wd]];
insert_d = 4.0; insert_depth = 6; m3_clear = 3.4;

// mains bay layout
ct_z = floor_t + ct_od/2 + 1;
ct1 = [mx0 + ct_od/2 + 3.5, 35];     // L1 (cradle clears the L1 WAGO holder)
ct2 = [mx1 - ct_od/2 - 1.5, 12];     // L2
wagos = [[mx0 + 15, 60], [mx1 - 15, 60], [mx0 + 15, 86], [mx1 - 15, 86]];   // L1, L2, N, G
wago_names = ["L1", "L2", "N", "G"];

module shell2d() { offset(r_corner) offset(-r_corner) translate([ox, oy]) square([L, Wd]); }
module outline2d() { union() { shell2d(); for (p = lugs) translate(p) circle(lug_r); } }

module boss(p, h, hole) {
    translate([p[0], p[1], 0]) difference() {
        cylinder(d = 8, h = h);
        if (hole > 0) translate([0, 0, h - insert_depth]) cylinder(d = hole, h = insert_depth + 0.1);
    }
}

module ct_cradle(c) {
    cw = ct_od + 8; cl = ct_w + 6;
    translate([c[0], c[1], 0]) difference() {
        translate([-cw/2, -cl/2, 0]) cube([cw, cl, ct_z]);
        translate([0, -ct_w/2 - 0.4, ct_z]) rotate([-90, 0, 0]) cylinder(d = ct_od + 0.8, h = ct_w + 0.8);
        translate([-cw/2 - 1, -2.5, floor_t + 1.5]) cube([cw + 2, 5, 2.2]);          // cable tie
        translate([0, -cl, ct_z]) rotate([-90, 0, 0]) cylinder(d = ct_id, h = 2*cl);
    }
}

// WAGO holder: low U-pocket, open on the wire-entry side (facing the bay's centre line),
// cable-tie slot across the floor; lever side up.
module wago_holder(c, face_left) {
    t = 2; hw = 5;                       // wall thickness, wall height
    pw = wago_w + 0.6; pd = wago_d + 0.6;
    translate([c[0], c[1], floor_t]) rotate([0, 0, face_left ? 90 : -90]) difference() {
        translate([-pw/2 - t, -pd/2 - t, 0]) cube([pw + 2*t, pd + t, hw]);   // open at +y (entry face)
        translate([-pw/2, -pd/2, -0.1]) cube([pw, pd + t + 1, hw + 1]);
    }
    translate([c[0] - 3, c[1] - (wago_w + 8)/2, 0]) difference() {          // tie bridge under it
        cube([6, wago_w + 8, floor_t + 0.01]);
    }
}

module base() {
    difference() {
        union() {
            linear_extrude(H) difference() {
                outline2d();
                translate([ix0, iy0]) square([mx1 - ix0, iy1 - iy0]);
            }
            linear_extrude(floor_t) outline2d();
            for (s = [0, 1]) translate([s ? ox + L : ox, oy + Wd/2, 0])
                linear_extrude(floor_t + 1) hull() {
                    translate([s ? -1 : 1, -12]) square([1, 24]);
                    translate([s ? 9 : -9, 0]) circle(7);
                }
            // low barrier between the board's right edge and the CT / WAGO area
            translate([bw + gap, iy0, 0]) cube([2.4, iy1 - iy0, pcb_z + bt + 4]);
            for (p = board_holes)  boss(p, pcb_z, insert_d);
            for (p = pzem_holes)   boss(p, pcb_z, 0);
            for (p = ext_supports) boss(p, pcb_z, 0);
            ct_cradle(ct1); ct_cradle(ct2);
            for (i = [0:3]) wago_holder(wagos[i], i % 2 == 1);
        }
        for (p = lugs) translate([p[0], p[1], H - insert_depth]) cylinder(d = insert_d, h = insert_depth + 1);
        for (s = [0, 1]) translate([s ? ox + L + 9 : ox - 9, oy + Wd/2, -1]) cylinder(d = mount_screw, h = 10);
        gz = floor_t + inner_h/2;
        for (y = [oy - 1, iy1 - 1]) translate([mcx, y, gz]) rotate([-90, 0, 0]) cylinder(d = gland_hole, h = wall + 2);
        usb_z = pcb_z + bt + devkit_lift + 1.6 + 1.6;
        translate([usb_x - usb_w/2, oy - 1, usb_z - usb_h/2]) cube([usb_w, wall + 2, usb_h]);
        translate([sensor_x[0], oy - 1, H - 7]) cube([sensor_x[1] - sensor_x[0], wall + 2, 8]);
        // cable-tie slots through the floor under each WAGO
        for (c = wagos) for (dy = [-(wago_w + 8)/2 + 1, (wago_w + 8)/2 - 4])
            translate([c[0] - 1.5, c[1] + dy, -1]) cube([3, 3, floor_t + 2]);
    }
}

module lbl(t, x, y, s) translate([x, y, lid_t - 0.6]) linear_extrude(1)
    text(t, size = s, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");

module lid() {
    difference() {
        union() {
            linear_extrude(lid_t) outline2d();
            translate([0, 0, -3]) linear_extrude(3) difference() {
                translate([ix0 + 0.4, iy0 + 0.4]) square([mx1 - ix0 - 0.8, iy1 - iy0 - 0.8]);
                translate([ix0 + 1.6, iy0 + 1.6]) square([mx1 - ix0 - 3.2, iy1 - iy0 - 3.2]);
                translate([sensor_x[0] - 1, iy0]) square([sensor_x[1] - sensor_x[0] + 2, 2]);
            }
        }
        for (p = lugs) translate([p[0], p[1], -1]) cylinder(d = m3_clear, h = lid_t + 2);
        for (p = lugs) translate([p[0], p[1], lid_t - 1.6]) cylinder(d = 6.2, h = 2);
        lbl("240V", mcx, iy1/2 + 8, 10);
        lbl("DISCONNECT", mcx, iy1/2 - 6, 4.5);
        lbl("BEFORE OPENING", mcx, iy1/2 - 13, 4.5);
        lbl("DRYER POWER", 60, 55, 7);
        lbl("NuVoxel LLC  V1.2", 60, 45, 4);
        lbl("USB", usb_x, iy0 + 6, 4);
    }
}

// ---------------- stand-ins for the assembly view ----------------
module board_ghost() {
    color("darkgreen") translate([0, 0, pcb_z]) cube([bw, bh, bt]);
    color("dimgray") translate([87.2, 1.0, pcb_z + bt]) cube([49.6, 30, hlk_h]);        // HLK-10M05
    color("seagreen") translate([127.3, 73.6, pcb_z + bt]) cube([10.9, 16.3, 11]);      // J9
    for (y = [68.5, 36.5]) color("seagreen") translate([107.5, y, pcb_z + bt]) cube([10.9, 11.3, 11]);  // J16 / J17
    color("royalblue") translate([1.3, 31.2, pcb_z + bt + devkit_lift]) cube([28, 70, 1.6]);
    for (y0 = [66.7, 34.7]) color("steelblue", 0.8) translate([36 - 2.5, y0 - 2.5, pzem_z]) {
        cube([73.6, 30, 1.6]);
        translate([60, 2, 1.6]) cube([13, 26, pzem_top]);
    }
    for (c = [ct1, ct2]) color("orange") translate([c[0], c[1] + ct_w/2, ct_z]) rotate([90, 0, 0])
        difference() { cylinder(d = ct_od, h = ct_w); translate([0, 0, -1]) cylinder(d = ct_id, h = ct_w + 2); }
    for (i = [0:3]) color("lightblue", 0.9) translate([wagos[i][0], wagos[i][1], floor_t])
        rotate([0, 0, i % 2 == 1 ? 90 : -90]) translate([-wago_w/2, -wago_d/2, 0]) cube([wago_w, wago_d, wago_h]);
    color("black") translate([ct1[0], iy0, ct_z]) rotate([-90, 0, 0]) cylinder(d = 5.3, h = 60);
    color("red")   translate([ct2[0], iy0, ct_z]) rotate([-90, 0, 0]) cylinder(d = 5.3, h = 60);
}

if (part == "base") base();
else if (part == "lid") translate([0, 0, lid_t]) rotate([180, 0, 0]) lid();
else {
    color("lightgray") base();
    board_ghost();
    color("white", 0.3) translate([0, 0, H]) lid();
}

echo(str("OUTSIDE: ", L, " x ", Wd, " x ", H + lid_t, " mm (without lugs/ears); inner height ", inner_h));
