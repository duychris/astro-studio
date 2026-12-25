-- One row for each day (Vietnam time) and kind: view, win, mac (from the page), update (fetched by the app itself). Nothing about who.
CREATE TABLE counts (day TEXT NOT NULL, what TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, what)) WITHOUT ROWID;
