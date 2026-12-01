-- UniEvents database (SQLite)
-- 1. Tables
PRAGMA foreign_keys = ON;

CREATE TABLE Admin (
    Admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    FirstName TEXT NOT NULL, LastName TEXT NOT NULL,
    University_Email TEXT NOT NULL UNIQUE, Password TEXT NOT NULL);

CREATE TABLE University (
    University_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Admin_id INTEGER NOT NULL REFERENCES Admin(Admin_id),
    University_Name TEXT NOT NULL, ShortName TEXT NOT NULL,
    Region TEXT NOT NULL, City TEXT NOT NULL, Website TEXT, EmailDomain TEXT NOT NULL);

CREATE TABLE UniversityOrganizer (
    UniversityOrganizer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    University_id INTEGER NOT NULL REFERENCES University(University_id),
    Name TEXT NOT NULL, Email TEXT NOT NULL UNIQUE, Phone TEXT, Password TEXT NOT NULL,
    IsVerified INTEGER NOT NULL DEFAULT 0);

CREATE TABLE Student (
    Student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    University_id INTEGER NOT NULL REFERENCES University(University_id),
    FirstName TEXT NOT NULL, LastName TEXT NOT NULL,
    University_Email TEXT NOT NULL UNIQUE, Phone TEXT, Region TEXT,
    Password TEXT NOT NULL, JoinDate TEXT NOT NULL,
    Major TEXT, AcademicLevel TEXT);

CREATE TABLE EventType (
    EventType_id INTEGER PRIMARY KEY AUTOINCREMENT,
    TypeName TEXT NOT NULL UNIQUE, Description TEXT);

CREATE TABLE Address (
    Address_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Street TEXT, City TEXT NOT NULL, Region TEXT NOT NULL,
    Building TEXT NOT NULL, Room TEXT);

CREATE TABLE Event (
    Event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    UniversityOrganizer_id INTEGER NOT NULL REFERENCES UniversityOrganizer(UniversityOrganizer_id),
    EventType_id INTEGER NOT NULL REFERENCES EventType(EventType_id),
    Address_id INTEGER NOT NULL REFERENCES Address(Address_id),
    Title TEXT NOT NULL, Description TEXT, EventDate TEXT NOT NULL, EventTime TEXT NOT NULL,
    EndTime TEXT NOT NULL,
    Capacity INTEGER NOT NULL DEFAULT 100, Requirements TEXT,
    Audience TEXT NOT NULL DEFAULT 'Both' CHECK (Audience IN ('Male','Female','Both')),
    Status TEXT NOT NULL DEFAULT 'Active');

CREATE TABLE Registration (
    Registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_id INTEGER NOT NULL REFERENCES Student(Student_id),
    Event_id INTEGER NOT NULL REFERENCES Event(Event_id),
    RegistrationDate TEXT NOT NULL, Status TEXT NOT NULL DEFAULT 'Registered',
    QRCode TEXT NOT NULL UNIQUE, UNIQUE(Student_id, Event_id));

CREATE TABLE Attendance (
    Attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Registration_id INTEGER NOT NULL UNIQUE REFERENCES Registration(Registration_id),  -- 0 or 1 attendance per registration
    AttendanceDate TEXT NOT NULL, AttendanceTime TEXT NOT NULL, Status TEXT NOT NULL DEFAULT 'Present');

CREATE TABLE Review (
    Review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_id INTEGER NOT NULL REFERENCES Student(Student_id),
    Event_id INTEGER NOT NULL REFERENCES Event(Event_id),
    Admin_id INTEGER REFERENCES Admin(Admin_id),
    Rating INTEGER CHECK (Rating IS NULL OR Rating BETWEEN 1 AND 5),   -- NULL = a comment without stars
    Comment TEXT, ReviewDate TEXT NOT NULL);

-- 2. Sample data (passwords are hashed with Werkzeug)

INSERT INTO "Admin" VALUES (1, 'Platform', 'Admin', 'admin@unievents.sa', 'scrypt:32768:8:1$iYArZfpOJErKNOFW$0287c91bfe6ff96bfc2e26ced3ed3257e09c0e3688f36a6f23766800ab7b1c8fb8a44a3d48447cfbbc430144316a0bb671171569e605ade78ea3e6737db01a38');

INSERT INTO "University" VALUES (1, 1, 'Jubail Industrial College', 'JIC', 'Eastern', 'Jubail', 'https://www.jic.edu.sa', 'jic.edu.sa');
INSERT INTO "University" VALUES (2, 1, 'King Abdulaziz University', 'KAU', 'Western', 'Jeddah', 'https://www.kau.edu.sa', 'kau.edu.sa');
INSERT INTO "University" VALUES (3, 1, 'King Saud University', 'KSU', 'Central', 'Riyadh', 'https://ksu.edu.sa', 'ksu.edu.sa');
INSERT INTO "University" VALUES (4, 1, 'King Fahd University of Petroleum & Minerals', 'KFUPM', 'Eastern', 'Dhahran', 'https://www.kfupm.edu.sa', 'kfupm.edu.sa');
INSERT INTO "University" VALUES (5, 1, 'Imam Abdulrahman Bin Faisal University', 'IAU', 'Eastern', 'Dammam', 'https://www.iau.edu.sa', 'iau.edu.sa');
INSERT INTO "University" VALUES (6, 1, 'Taibah University', 'Taibah', 'Western', 'Madinah', 'https://www.taibahu.edu.sa', 'taibahu.edu.sa');
INSERT INTO "University" VALUES (7, 1, 'King Khalid University', 'KKU', 'Southern', 'Abha', 'https://www.kku.edu.sa', 'kku.edu.sa');
INSERT INTO "University" VALUES (8, 1, 'University of Tabuk', 'UT', 'Northern', 'Tabuk', 'https://www.ut.edu.sa', 'ut.edu.sa');

INSERT INTO "UniversityOrganizer" VALUES (1, 1, 'JIC Student Activities', 'activities@jic.edu.sa', '0133400000', 'scrypt:32768:8:1$Fxt0MvV5UMiG3VDZ$26c02566beeb297ab5d2c7bfbdf9863866931e192c3ff6abdf71a6b9bd40a99b5b83d9697ea8f5e2af6cd30624bddf752822c27da888d3a2b47f8f0d7e96ab31', 1);
INSERT INTO "UniversityOrganizer" VALUES (2, 2, 'KAU Deanship of Student Affairs', 'events@kau.edu.sa', '0126400000', 'scrypt:32768:8:1$y0qQkA04bCbECdfk$3cd26081e6d600ab31e143e9c49396fba9f3248e2eb2bf336517f2216fe934f9fc46fd79db1548663c02408bd6acfb3a0ec2268548e0350f92a2afc43094e8f6', 1);
INSERT INTO "UniversityOrganizer" VALUES (3, 3, 'KSU Student Clubs', 'clubs@ksu.edu.sa', '0114670000', 'scrypt:32768:8:1$ygDRqdWwAB1a3IJz$89711f7324cb648809dbeb45c725592db985abac0f49f5e67506ae9b96aecccbc0c110549e94b767d02a6dd7172fe54540a60a0fa7877fa8c7a2b4611f053cde', 1);
INSERT INTO "UniversityOrganizer" VALUES (4, 4, 'KFUPM Innovation Center', 'innovation@kfupm.edu.sa', '0138600000', 'scrypt:32768:8:1$BhBtFDTU3msiQ0iD$b5a9f5836a79f5ac369f84748f99029ac9987d1d118df33bea7b796630eaa30a7ec6faf69d5cc346956636e346d8ce603fc1920ebcc7572d482a6badef81581e', 1);
INSERT INTO "UniversityOrganizer" VALUES (5, 5, 'IAU Community Office', 'community@iau.edu.sa', '0133330000', 'scrypt:32768:8:1$tspg3c6q4ULztmjW$04116ac84a339cc50eb379dbf0439ae01d3f083ecb53c302417bae3bae8c3304cc23764e914cb913bda2398c9c952b52e72bb8fff490a65c97e468d55055c2c2', 1);
INSERT INTO "UniversityOrganizer" VALUES (6, 6, 'Taibah Cultural Club', 'culture@taibahu.edu.sa', '0148618888', 'scrypt:32768:8:1$E0o6mCqvNiujbhc3$51af804a240f3479df10c63ed2837402210181681f1e4299b8c5896618901d1f1d188010a6376ba04f9b3cf4b6618782635c89ac4e6388094ec3bdd0b5568273', 0);

INSERT INTO "Student" VALUES (1, 1, 'Nora', 'Alahmari', 'nora@jic.edu.sa', '0551112233', 'Eastern', 'scrypt:32768:8:1$XAfHYeQhUrhh5Vr1$e34c1f13fb17463e70380e876e883d8b5da674c0a9f8ece223eed67944e50e40850f8225f802eab03b13825ebe7fc2fa6e10094b60bddd64194447bdb49f0e8d', '2026-06-23', 'Information Systems', 'Year 4');
INSERT INTO "Student" VALUES (2, 1, 'Abeer', 'Alyami', 'abeer@jic.edu.sa', '0552223344', 'Eastern', 'scrypt:32768:8:1$dL0JzR81ahenNnwU$105bb45eda668e95b00a358fb233597e611d081fe86b093c20318af41714607f1e76993d1aa1af7eb0323599e164f66739ffac457c2cb100eb247dd9e830830f', '2026-07-03', 'Information Systems', 'Year 4');
INSERT INTO "Student" VALUES (3, 2, 'Lama', 'Alharbi', 'lama@kau.edu.sa', '0553334455', 'Western', 'scrypt:32768:8:1$jNJjxYZlkappVOEX$a3a3094688ff24fa12a20f243ea9af7cbdd0043792485f73c6a0f37fc25fa9f864797687a821d9dce16891da431558a759e0b781b21fa175ab9e1c29cc938203', '2026-08-02', 'Computer Science', 'Year 3');
INSERT INTO "Student" VALUES (4, 3, 'Sara', 'Alqahtani', 'sara@ksu.edu.sa', '0554445566', 'Central', 'scrypt:32768:8:1$olAQDkEyer1Iwqjh$04f4dfac10bbbd267306080bc3b2636211aa6ccd8b2d5c05b9bd080b84831c250cb03cb1aaa0f8e92353433da7eb9271a304378e3e1d98655eb01e65486be519', '2026-08-27', 'Business Administration', 'Year 2');
INSERT INTO "Student" VALUES (5, 4, 'Yara', 'Alzahrani', 'yara@kfupm.edu.sa', '0555556677', 'Eastern', 'scrypt:32768:8:1$C2lxECsVjgE8kN7Q$17b9db5d3b776a18011643ea692965288f3f15dd46b4d169ca9dbc10fac27b550cd81cc4026eac7d5a488bfe7bc70f49a4bb9345e1d591187bf686d49654e67d', '2026-09-21', 'Engineering', 'Year 3');
INSERT INTO "Student" VALUES (6, 5, 'Hessa', 'Aldossary', 'hessa@iau.edu.sa', '0556667788', 'Eastern', 'scrypt:32768:8:1$AknP83mB0aKqdxV4$a3a68ef2349e143cfd62ff73f18b6c8bdcaec94033848f0351b65dac2eff74caf88efe6d2bf74fb12febf9bb209bb50f5a1f0c61ff562b20706500fe67ab76f4', '2026-10-21', 'Health Sciences', 'Year 1');
INSERT INTO "Student" VALUES (7, 1, 'Faisal', 'Alshehri', 'faisal@jic.edu.sa', '0515422999', 'Eastern', 'scrypt:32768:8:1$MYHc2w3uc8jkKHMf$6e7ddf052ed460093ca24ab13c5306463b7e724109fe974a20e39411d028793e6f802562024b18fc4cc7deb3707f0f057672d2b666f14c45885c6a984b7e4078', '2026-06-29', 'Computer Science', 'Year 2');
INSERT INTO "Student" VALUES (8, 1, 'Rakan', 'Alotaibi', 'rakan@jic.edu.sa', '0527269475', 'Eastern', 'scrypt:32768:8:1$py9OrBbgywpCClvW$6d29186b01a9a24e8e4956199e53bae024c18b8fa18f77c009425d4aba9636b76e5ca73fb0298b433de89fad081f11c98d5949f09cde321ad58408b3c3867958', '2026-07-28', 'Engineering', 'Year 4');
INSERT INTO "Student" VALUES (9, 1, 'Reem', 'Alshammari', 'reem@jic.edu.sa', '0558718607', 'Eastern', 'scrypt:32768:8:1$zzJ9Ht6VFuCBEC13$1b8b2b4125263d66c147a0b1a24c76d4ccf5b623b77a97127a54484c370841bdcd5c2cda10c669019807ef1d7a50fef86b95551bb94f603e4f5ae4043cbb6cc3', '2026-11-16', 'Arts & Humanities', 'Year 1');
INSERT INTO "Student" VALUES (10, 1, 'Omar', 'Alghamdi', 'omar@jic.edu.sa', '0522740616', 'Eastern', 'scrypt:32768:8:1$TSXXLIpu7D6176ZG$7aea9e7e5cc50c437bf49085ca436c6b798a7a26ea2aaaeca03490f6a371d2d05058ce8839cea44ffb5d6445dc936b539ab844a0f342ab4188696487e2daa94b', '2026-10-27', 'Business Administration', 'Year 3');
INSERT INTO "Student" VALUES (11, 2, 'Dana', 'Bakr', 'dana@kau.edu.sa', '0555901910', 'Western', 'scrypt:32768:8:1$5WjLfPZ5xBX2DDA0$faccf7e8ccc87ac2e49cc934c22cfd3fd396867256cc8eb60ac3e266c49b61989f2279aa6850a6f2091cbd383609a88c23b7a0274b812d3ff778616af11ba89e', '2026-09-12', 'Sciences', 'Year 1');
INSERT INTO "Student" VALUES (12, 2, 'Yousef', 'Alsulami', 'yousef@kau.edu.sa', '0532904637', 'Western', 'scrypt:32768:8:1$xaKVogBq73et9Mi8$a800708130d93aa11d49072caa1f33c9ef8a4310ca77dce6b7f9f533728c36809f21a0d3a7f8f988d5c27a2723eb19630b00c3e3eb1ef46110e4bd0d54fa7033', '2026-09-04', 'Information Systems', 'Year 3');
INSERT INTO "Student" VALUES (13, 2, 'Ghada', 'Alzahrani', 'ghada@kau.edu.sa', '0576048723', 'Western', 'scrypt:32768:8:1$JitPgyQzNsBVAsWZ$687a3ec912eb2bdf900447e1fb5e093c690cfbe1e1222c10faab95afdc05cc0cc7cdefba6d638d4ecb4e301501b73dc1fd138beaedb9af91e7e9f95e53303627', '2026-11-14', 'Health Sciences', 'Year 5+');
INSERT INTO "Student" VALUES (14, 2, 'Turki', 'Almalki', 'turki@kau.edu.sa', '0567707516', 'Western', 'scrypt:32768:8:1$gCYPuzdxROSl9Wad$bec0fbc08ebbd5aa0791e7172e4f3ead1351c892be41505378cc56f61b695808648c694908a140a8e329f2fe10681a0d1dc86babedf54d0ac71d0a8d9500865f', '2026-10-03', 'Computer Science', 'Year 2');
INSERT INTO "Student" VALUES (15, 3, 'Nouf', 'Alanazi', 'nouf@ksu.edu.sa', '0529977568', 'Central', 'scrypt:32768:8:1$hr3ODDF7IyQucruC$c02a012f2e9c407de3c1bcffd33be1044d836a9dda956e6e20431fff972625702d0b29878d1f9c01291fd2771b4a42a15e170d4b95f218ae986bdbefdef1d128', '2026-08-23', 'Engineering', 'Year 5+');
INSERT INTO "Student" VALUES (16, 3, 'Khalid', 'Alsubaie', 'khalid@ksu.edu.sa', '0575265398', 'Central', 'scrypt:32768:8:1$5l8CUwqR51Ka2SQU$4d3cf66ea71a9b18dd24f16236643e09a4960011dd77b7d9dc8e0fc60ac14b91f97e6f93185e88904e54315e111912df6788e30bd162414f8c74502e95b26e13', '2026-10-04', 'Arts & Humanities', 'Year 2');
INSERT INTO "Student" VALUES (17, 3, 'Maha', 'Aldosari', 'maha@ksu.edu.sa', '0540818353', 'Central', 'scrypt:32768:8:1$RDGIaeL6ui489N65$c6d6146337b58d16306496b0ae9a5e5d9b5af8de90ed9f834cf55a76e37e0b428314f51d268e199b795f5269e3684184a6ef9a6042a9c00be74feb449860a6d3', '2026-07-17', 'Business Administration', 'Year 4');
INSERT INTO "Student" VALUES (18, 3, 'Saad', 'Alrashidi', 'saad@ksu.edu.sa', '0533528009', 'Central', 'scrypt:32768:8:1$Bvfzpi4kA94dUdwQ$264cede9afaa10d3c88ca4cd3fd5f250b29ac8c1cd729301b87ff5db264ff5a4c499284566451db390488b01ee098c3d4c262a14b9f0529ff2728960c98180d0', '2026-08-16', 'Sciences', 'Year 1');
INSERT INTO "Student" VALUES (19, 4, 'Mohammed', 'Alqarni', 'mohammed@kfupm.edu.sa', '0538432423', 'Eastern', 'scrypt:32768:8:1$RxAaWFsLJ1An1679$459232ecc8e896ac0d284ae462eb97ad3b5cb943fe18eb7438a101a92b39d8c0fb736cfd9b10c77e27aa0cfe6dde712dd513a1c476862907770c815a171430e0', '2026-06-17', 'Information Systems', 'Year 4');
INSERT INTO "Student" VALUES (20, 4, 'Ali', 'Alhajri', 'ali@kfupm.edu.sa', '0568188810', 'Eastern', 'scrypt:32768:8:1$j8TWxUBx8zBtLIk4$562fe937911cec3bfa98b3cffdd61aca7d5fc415128266126bbade432fcd2b9340a01ea4e9e376e2ac7131755ce28868616790d7424749a7fb76c2b9fff04b1d', '2026-07-12', 'Health Sciences', 'Year 1');
INSERT INTO "Student" VALUES (21, 4, 'Jana', 'Alkhaldi', 'jana@kfupm.edu.sa', '0591706167', 'Eastern', 'scrypt:32768:8:1$cEtGBF3FzXsH1ppF$20ec768f3e0a4f2e4e851809e480b09c30a043c8c3037ed638398b9d72c1b951899664ecd32affae54903261460560050407e6ee43444cadca0437621d503b3e', '2026-07-06', 'Computer Science', 'Year 3');
INSERT INTO "Student" VALUES (22, 4, 'Bader', 'Almutairi', 'bader@kfupm.edu.sa', '0558340028', 'Eastern', 'scrypt:32768:8:1$fIJ6P4fWVGhW2DWg$8f3b27fa122024b714b69afeaf0866ba4ba496dfe17118060c526eec1ffb1b8034e38a55d008640a877b459ceb5dfaa014fe1a6d89f310ef9b69d16fc85f04cc', '2026-07-27', 'Engineering', 'Year 5+');
INSERT INTO "Student" VALUES (23, 5, 'Layan', 'Albuainain', 'layan@iau.edu.sa', '0592311310', 'Eastern', 'scrypt:32768:8:1$zxKCnKvGGTouZvVO$ad329287d42e60514edf4293593dec68fc09128824413b0a09689d24d2a4de879efa4bf97a228dcd458e3a3ab98a465bc22d98a2c96e2f70b3b2b5c74438b33b', '2026-10-20', 'Arts & Humanities', 'Year 3');
INSERT INTO "Student" VALUES (24, 5, 'Hamad', 'Aljaber', 'hamad@iau.edu.sa', '0532583334', 'Eastern', 'scrypt:32768:8:1$3MXqEvuZt06BkIdk$48b4d9dfe8ff2486cf0e3587db1f8e7006185a091be17a964e011c289f990e66ee717963b008f2476da45347e450ddc8202023460a8455c7ae295721e8e76fb2', '2026-07-21', 'Business Administration', 'Year 5+');
INSERT INTO "Student" VALUES (25, 5, 'Rawan', 'Alnaim', 'rawan@iau.edu.sa', '0539103904', 'Eastern', 'scrypt:32768:8:1$1jGeUmrsOGACXjg0$48b674f5938c5afe62780c65a72b42de57e98487aeeef4ad87f75c97a7650ddfa0f9c735687977d227a189671626fd3fb40049def6768dff522303ee616eab9f', '2026-07-11', 'Sciences', 'Year 2');
INSERT INTO "Student" VALUES (26, 5, 'Ziyad', 'Alkuwaiti', 'ziyad@iau.edu.sa', '0561593514', 'Eastern', 'scrypt:32768:8:1$6xgpkQftcDYq7xeO$92fee3e497497852f94cc8389fc11aaa4136c94ea34a329e197a97b1c2b27ac18b54cd71f576366045be3af7a16cb9908feb7d6bbe399dd188f8655c236987a1', '2026-06-16', 'Information Systems', 'Year 4');
INSERT INTO "Student" VALUES (27, 6, 'Asma', 'Aljohani', 'asma@taibahu.edu.sa', '0534332052', 'Western', 'scrypt:32768:8:1$nuwdDdBSHtarJs27$11856ef3af614743c8a2d327d81486a460656f11b36241234a27a69ad7e98fcee23df28910e60b01197e8ea936197352360135d3c754bfd0254c7f302b564ce9', '2026-09-03', 'Health Sciences', 'Year 2');
INSERT INTO "Student" VALUES (28, 6, 'Majed', 'Alahmadi', 'majed@taibahu.edu.sa', '0598326603', 'Western', 'scrypt:32768:8:1$m06u1HbVKZDfgfbL$f6697e85d3abc58aa9a46ec1179be7db0ee4886d45530b0b657d0aba24e97c27ee5cf3648e59b8834e3a14d64b3b7146e0212fca58e8ca43c203779ce89372b4', '2026-07-10', 'Computer Science', 'Year 4');
INSERT INTO "Student" VALUES (29, 7, 'Shahad', 'Alfaifi', 'shahad@kku.edu.sa', '0526242953', 'Southern', 'scrypt:32768:8:1$GNji7V6Ko1QpDcLQ$7bf7eecb92e313bf58953527c74d1975f85356c3ef5c87a6ec92f88948bae63efcd68efce70a4725b54d1b40d819076ff0453fd4e76803f1cb98739fd01819da', '2026-10-04', 'Engineering', 'Year 2');
INSERT INTO "Student" VALUES (30, 8, 'Nawaf', 'Alenezi', 'nawaf@ut.edu.sa', '0558461340', 'Northern', 'scrypt:32768:8:1$3Fh202M4wl74H6cP$a72b9e359e80b75f6cf85e9118714799d6e13f5224eb26165f72cf03749327d5465ef630fe21080608641bef49513087b522c6219602bbd5d99cc6e3b587bd0f', '2026-10-31', 'Arts & Humanities', 'Year 5+');

INSERT INTO "EventType" VALUES (1, 'Workshop', 'Hands-on practical session');
INSERT INTO "EventType" VALUES (2, 'Course', 'Structured learning over one or more sessions');
INSERT INTO "EventType" VALUES (3, 'Seminar', 'Talk or masterclass followed by discussion');
INSERT INTO "EventType" VALUES (4, 'Conference', 'Talks, panels and research presentations');
INSERT INTO "EventType" VALUES (5, 'Exhibition', 'Showcase, fair or screening');
INSERT INTO "EventType" VALUES (6, 'Competition', 'Hackathons, contests and challenges');
INSERT INTO "EventType" VALUES (7, 'Sports Event', 'Tournaments, races and matches');
INSERT INTO "EventType" VALUES (8, 'Networking Event', 'Meet students, alumni and companies');

INSERT INTO "Address" VALUES (1, 'King Faisal Road', 'Jubail', 'Eastern', 'JIC Main Hall', NULL);
INSERT INTO "Address" VALUES (2, 'King Faisal Road', 'Jubail', 'Eastern', 'JIC Building B', 'Lab 204');
INSERT INTO "Address" VALUES (3, 'Abdullah Al-Sulayman Street', 'Jeddah', 'Western', 'KAU Conference Center', NULL);
INSERT INTO "Address" VALUES (4, 'Abdullah Al-Sulayman Street', 'Jeddah', 'Western', 'KAU Cultural Square', NULL);
INSERT INTO "Address" VALUES (5, 'King Khalid Road', 'Riyadh', 'Central', 'KSU Sports Complex', NULL);
INSERT INTO "Address" VALUES (6, 'King Khalid Road', 'Riyadh', 'Central', 'KSU College of Business', 'Hall 3');
INSERT INTO "Address" VALUES (7, 'University Boulevard', 'Dhahran', 'Eastern', 'KFUPM Building 54', NULL);
INSERT INTO "Address" VALUES (8, 'University Boulevard', 'Dhahran', 'Eastern', 'KFUPM Innovation Lab', NULL);
INSERT INTO "Address" VALUES (9, 'King Faisal Road', 'Dammam', 'Eastern', 'IAU Conference Hall', NULL);
INSERT INTO "Address" VALUES (10, 'King Faisal Road', 'Dammam', 'Eastern', 'IAU Exhibition Hall', NULL);
INSERT INTO "Address" VALUES (11, 'Abdullah Al-Sulayman Street', 'Jeddah', 'Western', 'KAU Faculty of Computing', NULL);
INSERT INTO "Address" VALUES (12, 'King Faisal Road', 'Jubail', 'Eastern', 'JIC Sports Field', NULL);
INSERT INTO "Address" VALUES (13, 'King Khalid Road', 'Riyadh', 'Central', 'KSU Theatre', NULL);
INSERT INTO "Address" VALUES (14, 'King Faisal Road', 'Jubail', 'Eastern', 'JIC Building B', 'Lab 204');
INSERT INTO "Address" VALUES (15, 'King Faisal Road', 'Jubail', 'Eastern', 'JIC Main Hall', NULL);
INSERT INTO "Address" VALUES (16, 'King Faisal Road', 'Jubail', 'Eastern', 'JIC Exhibition Hall', NULL);
INSERT INTO "Address" VALUES (17, 'Abdullah Al-Sulayman Street', 'Jeddah', 'Western', 'KAU Conference Center', NULL);
INSERT INTO "Address" VALUES (18, 'King Khalid Road', 'Riyadh', 'Central', 'KSU College of Business', NULL);
INSERT INTO "Address" VALUES (19, 'University Boulevard', 'Dhahran', 'Eastern', 'KFUPM Innovation Lab', NULL);
INSERT INTO "Address" VALUES (20, 'King Faisal Road', 'Dammam', 'Eastern', 'IAU College of Medicine', NULL);
INSERT INTO "Address" VALUES (21, 'Abdullah Al-Sulayman Street', 'Jeddah', 'Western', 'KAU Faculty of Computing', NULL);

INSERT INTO "Event" VALUES (1, 1, 6, 1, 'Industrial AI Hackathon', 'A 24-hour hackathon on predictive maintenance and plant safety using real industrial datasets. Teams of 3–5 build a working prototype and pitch to judges from local industry.', '2026-12-06', '09:00', '21:00', 120, 'Team of 3–5 students. Bring a laptop.', 'Both', 'Active');
INSERT INTO "Event" VALUES (2, 1, 2, 2, 'Excel for Business Analytics', 'A short course on pivot tables, Power Query and dashboards. Certificate of completion included.', '2026-12-03', '13:00', '16:00', 40, 'Laptop with Microsoft Excel installed.', 'Female', 'Active');
INSERT INTO "Event" VALUES (3, 2, 4, 3, 'Research Day: Health Sciences', 'Graduate and undergraduate researchers present posters and short talks on public health, nursing and pharmacy.', '2026-12-09', '10:00', '15:00', 300, 'Open to all students. Poster presenters register separately.', 'Both', 'Active');
INSERT INTO "Event" VALUES (4, 2, 5, 4, 'Hijazi Heritage Evening', 'Traditional music, calligraphy corner and a guided walk through the history of Al-Balad architecture.', '2026-12-12', '19:30', '22:00', 250, 'None.', 'Male', 'Active');
INSERT INTO "Event" VALUES (5, 3, 7, 5, 'Inter-University Futsal Cup', 'Eight universities compete in a two-day futsal knockout. Spectators welcome; teams register through their sports office.', '2026-12-15', '16:00', '21:00', 400, 'Spectator registration only.', 'Both', 'Active');
INSERT INTO "Event" VALUES (6, 3, 3, 6, 'Public Speaking Masterclass', 'Structure a talk, handle Q&A and present with confidence. Led by KSU Toastmasters.', '2026-12-05', '18:00', '20:00', 80, 'None.', 'Female', 'Active');
INSERT INTO "Event" VALUES (7, 4, 4, 7, 'Cloud & Cybersecurity Summit', 'Talks from Saudi cloud providers and a capture-the-flag challenge for students.', '2026-12-20', '09:30', '15:30', 200, 'University ID at the entrance.', 'Both', 'Active');
INSERT INTO "Event" VALUES (8, 4, 1, 8, '3D Printing Bootcamp', 'From CAD model to printed part. Small groups, hands-on machine time.', '2026-12-08', '14:00', '17:00', 24, 'Basic CAD knowledge helpful.', 'Both', 'Active');
INSERT INTO "Event" VALUES (9, 5, 8, 9, 'Young Engineers Networking Night', 'Meet engineers from Eastern Province companies, alumni and students from other universities.', '2026-12-04', '19:00', '22:00', 150, 'Bring your CV or LinkedIn QR code.', 'Male', 'Active');
INSERT INTO "Event" VALUES (10, 5, 5, 10, 'Medical Career Fair', 'Meet hospitals and health companies hiring interns and graduates.', '2026-12-18', '10:00', '14:00', 500, 'Bring printed CVs.', 'Both', 'Active');
INSERT INTO "Event" VALUES (11, 2, 1, 11, 'Mobile App Design Sprint', 'Design and prototype an app in Figma in one day with mentors from Jeddah startups.', '2026-12-24', '09:00', '17:00', 60, 'Laptop with Figma account.', 'Female', 'Active');
INSERT INTO "Event" VALUES (12, 1, 7, 12, 'Campus Fun Run 5K', 'A 5 km run around the JIC campus. Medals for all finishers.', '2026-12-27', '06:30', '08:30', 300, 'None.', 'Both', 'Active');
INSERT INTO "Event" VALUES (13, 3, 5, 13, 'Saudi Film Night', 'Screening of short films by Saudi student filmmakers followed by a director Q&A.', '2026-11-24', '20:00', '22:30', 200, 'None.', 'Both', 'Active');
INSERT INTO "Event" VALUES (14, 1, 1, 14, 'Python for Data Analysis', 'Pandas, charts and a mini project with real college data.', '2026-10-21', '13:00', '16:00', 30, 'Laptop with Python installed.', 'Both', 'Active');
INSERT INTO "Event" VALUES (15, 1, 3, 15, 'Cybersecurity Awareness Talk', 'How to protect your accounts, phone and data on campus.', '2026-11-05', '11:00', '12:30', 80, 'None.', 'Both', 'Active');
INSERT INTO "Event" VALUES (16, 1, 5, 16, 'Senior Projects Exhibition', 'Graduating students present their capstone projects to industry visitors.', '2026-11-18', '10:00', '14:00', 150, 'None.', 'Both', 'Active');
INSERT INTO "Event" VALUES (17, 2, 4, 17, 'Jeddah Tech Conference', 'Keynotes and panels on AI, fintech and smart cities.', '2026-10-06', '09:00', '16:00', 200, 'University ID.', 'Both', 'Active');
INSERT INTO "Event" VALUES (18, 3, 6, 18, 'Business Case Competition', 'Teams solve a real company case and pitch to judges.', '2026-10-31', '16:00', '21:00', 60, 'Teams of 4.', 'Female', 'Active');
INSERT INTO "Event" VALUES (19, 4, 1, 19, 'Arduino & IoT Workshop', 'Build a sensor project with Arduino and send data to the cloud.', '2026-11-12', '14:00', '17:00', 30, 'None.', 'Male', 'Active');
INSERT INTO "Event" VALUES (20, 5, 2, 20, 'First Aid Certification Course', 'Hands-on first aid and CPR training with a certificate.', '2026-09-21', '09:00', '13:00', 40, 'None.', 'Female', 'Active');
INSERT INTO "Event" VALUES (21, 2, 8, 21, 'Women in Tech Meetup', 'Talks and networking with women working in Saudi tech companies.', '2026-11-22', '18:00', '21:00', 100, 'None.', 'Female', 'Active');

INSERT INTO "Registration" VALUES (1, 1, 1, '2026-11-30 18:40', 'Registered', 'UE-7F3A21C4');
INSERT INTO "Registration" VALUES (2, 1, 9, '2026-11-30 18:40', 'Registered', 'UE-1B88D0E2');
INSERT INTO "Registration" VALUES (3, 1, 13, '2026-11-19 10:30', 'Attended', 'UE-55AC90F1');
INSERT INTO "Registration" VALUES (4, 2, 1, '2026-11-30 18:40', 'Registered', 'UE-A2C4E6F8');
INSERT INTO "Registration" VALUES (5, 3, 1, '2026-11-30 18:40', 'Registered', 'UE-3D5F7A9B');
INSERT INTO "Registration" VALUES (6, 4, 1, '2026-11-30 18:40', 'Registered', 'UE-C0FFEE01');
INSERT INTO "Registration" VALUES (7, 5, 1, '2026-11-30 18:40', 'Registered', 'UE-B16B00B5');
INSERT INTO "Registration" VALUES (8, 6, 2, '2026-11-30 18:40', 'Registered', 'UE-D15EA5E0');
INSERT INTO "Registration" VALUES (9, 3, 3, '2026-11-30 18:40', 'Registered', 'UE-0DDBA11F');
INSERT INTO "Registration" VALUES (10, 2, 2, '2026-11-30 18:40', 'Registered', 'UE-FEEDF00D');
INSERT INTO "Registration" VALUES (11, 4, 5, '2026-11-30 18:40', 'Registered', 'UE-BADC0DE1');
INSERT INTO "Registration" VALUES (12, 5, 7, '2026-11-30 18:40', 'Registered', 'UE-ACE0FBA5');
INSERT INTO "Registration" VALUES (13, 9, 1, '2026-11-30 12:00', 'Registered', 'UE-CE03D645');
INSERT INTO "Registration" VALUES (14, 14, 1, '2026-11-30 12:00', 'Registered', 'UE-53DFFB14');
INSERT INTO "Registration" VALUES (15, 15, 1, '2026-11-30 12:00', 'Registered', 'UE-6CAE4C71');
INSERT INTO "Registration" VALUES (16, 13, 1, '2026-11-26 12:00', 'Registered', 'UE-E4F97825');
INSERT INTO "Registration" VALUES (17, 26, 1, '2026-11-20 12:00', 'Registered', 'UE-2802D360');
INSERT INTO "Registration" VALUES (18, 8, 1, '2026-11-30 12:00', 'Registered', 'UE-D0073896');
INSERT INTO "Registration" VALUES (19, 24, 2, '2026-11-19 12:00', 'Registered', 'UE-B28DDF30');
INSERT INTO "Registration" VALUES (20, 23, 2, '2026-11-23 12:00', 'Registered', 'UE-5547294D');
INSERT INTO "Registration" VALUES (21, 26, 2, '2026-11-26 12:00', 'Registered', 'UE-F509F2F9');
INSERT INTO "Registration" VALUES (22, 25, 2, '2026-11-18 12:00', 'Registered', 'UE-BBBC569B');
INSERT INTO "Registration" VALUES (23, 17, 2, '2026-11-29 12:00', 'Registered', 'UE-1A744917');
INSERT INTO "Registration" VALUES (24, 21, 3, '2026-11-30 12:00', 'Registered', 'UE-6F1CF744');
INSERT INTO "Registration" VALUES (25, 7, 3, '2026-11-21 12:00', 'Registered', 'UE-F14E3145');
INSERT INTO "Registration" VALUES (26, 22, 3, '2026-11-19 12:00', 'Cancelled', 'UE-C2C2F7C8');
INSERT INTO "Registration" VALUES (27, 20, 3, '2026-11-25 12:00', 'Registered', 'UE-23224EF2');
INSERT INTO "Registration" VALUES (28, 8, 3, '2026-11-19 12:00', 'Registered', 'UE-CAE09F48');
INSERT INTO "Registration" VALUES (29, 23, 3, '2026-11-24 12:00', 'Registered', 'UE-371220BB');
INSERT INTO "Registration" VALUES (30, 19, 3, '2026-11-21 12:00', 'Registered', 'UE-0A0F1DE8');
INSERT INTO "Registration" VALUES (31, 27, 3, '2026-11-30 12:00', 'Registered', 'UE-455B5BDF');
INSERT INTO "Registration" VALUES (32, 14, 5, '2026-11-30 12:00', 'Cancelled', 'UE-E82B6C99');
INSERT INTO "Registration" VALUES (33, 30, 5, '2026-11-30 12:00', 'Registered', 'UE-461B256E');
INSERT INTO "Registration" VALUES (34, 15, 5, '2026-11-26 12:00', 'Registered', 'UE-9A038AF7');
INSERT INTO "Registration" VALUES (35, 27, 5, '2026-11-30 12:00', 'Registered', 'UE-A9550EA2');
INSERT INTO "Registration" VALUES (36, 23, 5, '2026-11-30 12:00', 'Registered', 'UE-354D02DC');
INSERT INTO "Registration" VALUES (37, 18, 5, '2026-11-30 12:00', 'Registered', 'UE-DF220B44');
INSERT INTO "Registration" VALUES (38, 26, 5, '2026-11-25 12:00', 'Registered', 'UE-6A148CA7');
INSERT INTO "Registration" VALUES (39, 11, 6, '2026-11-30 12:00', 'Registered', 'UE-A87D4FAC');
INSERT INTO "Registration" VALUES (40, 19, 6, '2026-11-23 12:00', 'Registered', 'UE-086E6FE5');
INSERT INTO "Registration" VALUES (41, 17, 6, '2026-11-16 12:00', 'Registered', 'UE-6B8A8765');
INSERT INTO "Registration" VALUES (42, 14, 6, '2026-11-24 12:00', 'Registered', 'UE-F55FFB93');
INSERT INTO "Registration" VALUES (43, 22, 6, '2026-11-21 12:00', 'Registered', 'UE-41923FB7');
INSERT INTO "Registration" VALUES (44, 27, 7, '2026-11-30 12:00', 'Registered', 'UE-BBF3B3AC');
INSERT INTO "Registration" VALUES (45, 16, 7, '2026-11-30 12:00', 'Registered', 'UE-073512E5');
INSERT INTO "Registration" VALUES (46, 11, 7, '2026-11-30 12:00', 'Registered', 'UE-9EE49460');
INSERT INTO "Registration" VALUES (47, 15, 7, '2026-11-30 12:00', 'Registered', 'UE-E4D50305');
INSERT INTO "Registration" VALUES (48, 17, 7, '2026-11-30 12:00', 'Registered', 'UE-95DEBE9B');
INSERT INTO "Registration" VALUES (49, 24, 7, '2026-11-30 12:00', 'Registered', 'UE-4D5C3439');
INSERT INTO "Registration" VALUES (50, 9, 9, '2026-11-30 12:00', 'Cancelled', 'UE-7A2D7BF1');
INSERT INTO "Registration" VALUES (51, 18, 9, '2026-11-30 12:00', 'Cancelled', 'UE-60F59FAC');
INSERT INTO "Registration" VALUES (52, 23, 9, '2026-11-30 12:00', 'Registered', 'UE-CAE1E5AF');
INSERT INTO "Registration" VALUES (53, 30, 9, '2026-11-21 12:00', 'Registered', 'UE-57B80709');
INSERT INTO "Registration" VALUES (54, 28, 9, '2026-11-26 12:00', 'Cancelled', 'UE-8C1CFF12');
INSERT INTO "Registration" VALUES (55, 10, 9, '2026-11-16 12:00', 'Registered', 'UE-8327FD18');
INSERT INTO "Registration" VALUES (56, 7, 10, '2026-11-30 12:00', 'Registered', 'UE-1A1B4262');
INSERT INTO "Registration" VALUES (57, 24, 10, '2026-11-30 12:00', 'Registered', 'UE-A3BCAE3F');
INSERT INTO "Registration" VALUES (58, 18, 10, '2026-11-30 12:00', 'Registered', 'UE-347D4577');
INSERT INTO "Registration" VALUES (59, 16, 10, '2026-11-30 12:00', 'Registered', 'UE-8B602428');
INSERT INTO "Registration" VALUES (60, 28, 10, '2026-11-30 12:00', 'Cancelled', 'UE-B8DD1DBB');
INSERT INTO "Registration" VALUES (61, 12, 11, '2026-11-30 12:00', 'Registered', 'UE-823266AA');
INSERT INTO "Registration" VALUES (62, 16, 11, '2026-11-30 12:00', 'Registered', 'UE-691961D0');
INSERT INTO "Registration" VALUES (63, 24, 11, '2026-11-30 12:00', 'Registered', 'UE-3B817156');
INSERT INTO "Registration" VALUES (64, 8, 11, '2026-11-30 12:00', 'Registered', 'UE-01434718');
INSERT INTO "Registration" VALUES (65, 8, 12, '2026-11-30 12:00', 'Registered', 'UE-D237B0D3');
INSERT INTO "Registration" VALUES (66, 14, 12, '2026-11-30 12:00', 'Registered', 'UE-B07AE12E');
INSERT INTO "Registration" VALUES (67, 19, 12, '2026-11-30 12:00', 'Registered', 'UE-7316E728');
INSERT INTO "Registration" VALUES (68, 27, 13, '2026-11-05 12:00', 'Attended', 'UE-51895449');
INSERT INTO "Registration" VALUES (69, 8, 13, '2026-11-06 12:00', 'Attended', 'UE-FA813BD1');
INSERT INTO "Registration" VALUES (70, 14, 13, '2026-11-14 12:00', 'Attended', 'UE-447D084A');
INSERT INTO "Registration" VALUES (71, 12, 13, '2026-11-12 12:00', 'Attended', 'UE-B5BACB56');
INSERT INTO "Registration" VALUES (72, 16, 13, '2026-11-20 12:00', 'Cancelled', 'UE-26E6F67F');
INSERT INTO "Registration" VALUES (73, 28, 13, '2026-11-18 12:00', 'Attended', 'UE-660C7FC7');
INSERT INTO "Registration" VALUES (74, 26, 13, '2026-11-19 12:00', 'Cancelled', 'UE-A2341994');
INSERT INTO "Registration" VALUES (75, 29, 13, '2026-11-19 12:00', 'Attended', 'UE-16FB32D1');
INSERT INTO "Registration" VALUES (76, 7, 13, '2026-11-12 12:00', 'Attended', 'UE-3F77AC29');
INSERT INTO "Registration" VALUES (77, 30, 13, '2026-11-15 12:00', 'Attended', 'UE-1EF9676C');
INSERT INTO "Registration" VALUES (78, 26, 14, '2026-10-12 12:00', 'Attended', 'UE-B1AB8397');
INSERT INTO "Registration" VALUES (79, 12, 14, '2026-10-07 12:00', 'Attended', 'UE-4E825864');
INSERT INTO "Registration" VALUES (80, 9, 14, '2026-10-03 12:00', 'Cancelled', 'UE-8A07B267');
INSERT INTO "Registration" VALUES (81, 20, 14, '2026-10-15 12:00', 'Attended', 'UE-D587664B');
INSERT INTO "Registration" VALUES (82, 21, 14, '2026-10-12 12:00', 'Registered', 'UE-201F0E57');
INSERT INTO "Registration" VALUES (83, 30, 14, '2026-10-20 12:00', 'Attended', 'UE-2944CF36');
INSERT INTO "Registration" VALUES (84, 3, 14, '2026-10-15 12:00', 'Attended', 'UE-36C35DEC');
INSERT INTO "Registration" VALUES (85, 17, 14, '2026-10-16 12:00', 'Attended', 'UE-A1EEAC95');
INSERT INTO "Registration" VALUES (86, 13, 14, '2026-10-09 12:00', 'Attended', 'UE-0751E7FE');
INSERT INTO "Registration" VALUES (87, 11, 14, '2026-10-12 12:00', 'Attended', 'UE-66CBA331');
INSERT INTO "Registration" VALUES (88, 24, 14, '2026-10-07 12:00', 'Attended', 'UE-C7719E41');
INSERT INTO "Registration" VALUES (89, 25, 14, '2026-10-19 12:00', 'Attended', 'UE-B5216396');
INSERT INTO "Registration" VALUES (90, 15, 14, '2026-10-02 12:00', 'Attended', 'UE-01339AF0');
INSERT INTO "Registration" VALUES (91, 6, 14, '2026-10-15 12:00', 'Attended', 'UE-18D63263');
INSERT INTO "Registration" VALUES (92, 23, 14, '2026-10-09 12:00', 'Attended', 'UE-50BF8CFD');
INSERT INTO "Registration" VALUES (93, 8, 14, '2026-10-07 12:00', 'Registered', 'UE-8196E2B6');
INSERT INTO "Registration" VALUES (94, 2, 14, '2026-10-20 12:00', 'Cancelled', 'UE-6150DE75');
INSERT INTO "Registration" VALUES (95, 16, 14, '2026-10-01 12:00', 'Cancelled', 'UE-CC842A04');
INSERT INTO "Registration" VALUES (96, 29, 14, '2026-10-08 12:00', 'Attended', 'UE-89984456');
INSERT INTO "Registration" VALUES (97, 10, 14, '2026-10-03 12:00', 'Registered', 'UE-4F9F3F60');
INSERT INTO "Registration" VALUES (98, 18, 14, '2026-10-13 12:00', 'Attended', 'UE-5320149B');
INSERT INTO "Registration" VALUES (99, 14, 14, '2026-10-14 12:00', 'Attended', 'UE-443B8877');
INSERT INTO "Registration" VALUES (100, 4, 14, '2026-10-10 12:00', 'Registered', 'UE-910CF6C0');
INSERT INTO "Registration" VALUES (101, 19, 14, '2026-10-17 12:00', 'Registered', 'UE-E1528976');
INSERT INTO "Registration" VALUES (102, 5, 15, '2026-11-03 12:00', 'Registered', 'UE-E1E1EE03');
INSERT INTO "Registration" VALUES (103, 19, 15, '2026-10-29 12:00', 'Registered', 'UE-98EC6697');
INSERT INTO "Registration" VALUES (104, 29, 15, '2026-10-24 12:00', 'Attended', 'UE-E5E2A230');
INSERT INTO "Registration" VALUES (105, 20, 15, '2026-10-24 12:00', 'Cancelled', 'UE-63306B45');
INSERT INTO "Registration" VALUES (106, 15, 15, '2026-11-03 12:00', 'Attended', 'UE-3CE8159E');
INSERT INTO "Registration" VALUES (107, 18, 15, '2026-10-19 12:00', 'Attended', 'UE-79FC586A');
INSERT INTO "Registration" VALUES (108, 12, 15, '2026-10-24 12:00', 'Attended', 'UE-648EF6FC');
INSERT INTO "Registration" VALUES (109, 1, 15, '2026-10-31 12:00', 'Registered', 'UE-470774F9');
INSERT INTO "Registration" VALUES (110, 3, 15, '2026-10-16 12:00', 'Cancelled', 'UE-A552F6CF');
INSERT INTO "Registration" VALUES (111, 22, 15, '2026-10-27 12:00', 'Registered', 'UE-AC0EAD8C');
INSERT INTO "Registration" VALUES (112, 28, 15, '2026-10-20 12:00', 'Attended', 'UE-D5978C22');
INSERT INTO "Registration" VALUES (113, 23, 15, '2026-11-03 12:00', 'Registered', 'UE-DA9B76CF');
INSERT INTO "Registration" VALUES (114, 27, 15, '2026-10-24 12:00', 'Cancelled', 'UE-7145E6D9');
INSERT INTO "Registration" VALUES (115, 24, 15, '2026-10-24 12:00', 'Attended', 'UE-09E71B19');
INSERT INTO "Registration" VALUES (116, 13, 15, '2026-10-18 12:00', 'Attended', 'UE-83119EFB');
INSERT INTO "Registration" VALUES (117, 10, 15, '2026-10-28 12:00', 'Cancelled', 'UE-C1DE8E07');
INSERT INTO "Registration" VALUES (118, 25, 15, '2026-10-26 12:00', 'Registered', 'UE-085CAB19');
INSERT INTO "Registration" VALUES (119, 6, 15, '2026-10-18 12:00', 'Attended', 'UE-88D8C026');
INSERT INTO "Registration" VALUES (120, 9, 15, '2026-10-20 12:00', 'Attended', 'UE-3EE30DCC');
INSERT INTO "Registration" VALUES (121, 2, 15, '2026-11-04 12:00', 'Attended', 'UE-047BCD43');
INSERT INTO "Registration" VALUES (122, 7, 15, '2026-10-19 12:00', 'Registered', 'UE-D384B32D');
INSERT INTO "Registration" VALUES (123, 4, 15, '2026-10-21 12:00', 'Attended', 'UE-5A6D5705');
INSERT INTO "Registration" VALUES (124, 30, 15, '2026-10-17 12:00', 'Registered', 'UE-61FA146D');
INSERT INTO "Registration" VALUES (125, 17, 15, '2026-10-23 12:00', 'Attended', 'UE-B3EBCBE2');
INSERT INTO "Registration" VALUES (126, 14, 15, '2026-10-19 12:00', 'Attended', 'UE-F5345476');
INSERT INTO "Registration" VALUES (127, 11, 15, '2026-10-27 12:00', 'Attended', 'UE-6FABF7DF');
INSERT INTO "Registration" VALUES (128, 16, 15, '2026-10-22 12:00', 'Cancelled', 'UE-D7E38760');
INSERT INTO "Registration" VALUES (129, 26, 15, '2026-10-24 12:00', 'Attended', 'UE-6A89795B');
INSERT INTO "Registration" VALUES (130, 8, 15, '2026-11-03 12:00', 'Registered', 'UE-B3E039A2');
INSERT INTO "Registration" VALUES (131, 21, 15, '2026-10-21 12:00', 'Cancelled', 'UE-DBDB8649');
INSERT INTO "Registration" VALUES (132, 12, 16, '2026-11-04 12:00', 'Attended', 'UE-08964571');
INSERT INTO "Registration" VALUES (133, 10, 16, '2026-10-31 12:00', 'Attended', 'UE-7DBCF955');
INSERT INTO "Registration" VALUES (134, 27, 16, '2026-11-11 12:00', 'Attended', 'UE-7D587BC3');
INSERT INTO "Registration" VALUES (135, 18, 16, '2026-10-30 12:00', 'Attended', 'UE-540E7BDB');
INSERT INTO "Registration" VALUES (136, 29, 16, '2026-11-09 12:00', 'Attended', 'UE-84DC15FE');
INSERT INTO "Registration" VALUES (137, 30, 16, '2026-10-31 12:00', 'Attended', 'UE-B1C292EE');
INSERT INTO "Registration" VALUES (138, 13, 16, '2026-11-05 12:00', 'Cancelled', 'UE-8915EFFA');
INSERT INTO "Registration" VALUES (139, 23, 16, '2026-11-09 12:00', 'Attended', 'UE-A39C98C7');
INSERT INTO "Registration" VALUES (140, 2, 16, '2026-11-14 12:00', 'Attended', 'UE-03B416DC');
INSERT INTO "Registration" VALUES (141, 28, 16, '2026-11-02 12:00', 'Attended', 'UE-BBB76677');
INSERT INTO "Registration" VALUES (142, 11, 16, '2026-11-12 12:00', 'Attended', 'UE-4124FAA7');
INSERT INTO "Registration" VALUES (143, 15, 16, '2026-10-31 12:00', 'Attended', 'UE-EB8812B0');
INSERT INTO "Registration" VALUES (144, 25, 16, '2026-11-11 12:00', 'Attended', 'UE-25DB271B');
INSERT INTO "Registration" VALUES (145, 7, 16, '2026-11-09 12:00', 'Cancelled', 'UE-41765518');
INSERT INTO "Registration" VALUES (146, 22, 16, '2026-11-11 12:00', 'Cancelled', 'UE-F9339EBD');
INSERT INTO "Registration" VALUES (147, 16, 16, '2026-11-15 12:00', 'Attended', 'UE-B942FFF6');
INSERT INTO "Registration" VALUES (148, 5, 16, '2026-10-29 12:00', 'Attended', 'UE-D934B3D6');
INSERT INTO "Registration" VALUES (149, 26, 16, '2026-11-13 12:00', 'Attended', 'UE-AC404664');
INSERT INTO "Registration" VALUES (150, 24, 16, '2026-11-08 12:00', 'Attended', 'UE-7B40CBA2');
INSERT INTO "Registration" VALUES (151, 14, 16, '2026-11-13 12:00', 'Attended', 'UE-9742130F');
INSERT INTO "Registration" VALUES (152, 20, 16, '2026-11-01 12:00', 'Attended', 'UE-75D65F82');
INSERT INTO "Registration" VALUES (153, 21, 16, '2026-11-05 12:00', 'Attended', 'UE-2334DA3A');
INSERT INTO "Registration" VALUES (154, 3, 16, '2026-11-06 12:00', 'Attended', 'UE-382206F9');
INSERT INTO "Registration" VALUES (155, 1, 16, '2026-11-01 12:00', 'Attended', 'UE-E44F10A6');
INSERT INTO "Registration" VALUES (156, 8, 16, '2026-11-04 12:00', 'Registered', 'UE-AE07390C');
INSERT INTO "Registration" VALUES (157, 17, 16, '2026-11-06 12:00', 'Cancelled', 'UE-04B12773');
INSERT INTO "Registration" VALUES (158, 6, 16, '2026-11-01 12:00', 'Cancelled', 'UE-8994ABED');
INSERT INTO "Registration" VALUES (159, 9, 16, '2026-11-04 12:00', 'Attended', 'UE-59B38890');
INSERT INTO "Registration" VALUES (160, 4, 16, '2026-11-07 12:00', 'Attended', 'UE-0783C113');
INSERT INTO "Registration" VALUES (161, 19, 16, '2026-10-31 12:00', 'Attended', 'UE-385462F0');
INSERT INTO "Registration" VALUES (162, 8, 17, '2026-10-04 12:00', 'Registered', 'UE-707507B9');
INSERT INTO "Registration" VALUES (163, 10, 17, '2026-09-29 12:00', 'Cancelled', 'UE-3CB66A8C');
INSERT INTO "Registration" VALUES (164, 15, 17, '2026-09-26 12:00', 'Attended', 'UE-C3B0EAEC');
INSERT INTO "Registration" VALUES (165, 14, 17, '2026-10-05 12:00', 'Registered', 'UE-8F9C6DA6');
INSERT INTO "Registration" VALUES (166, 17, 17, '2026-09-19 12:00', 'Attended', 'UE-DD18E571');
INSERT INTO "Registration" VALUES (167, 11, 17, '2026-09-17 12:00', 'Registered', 'UE-E6691139');
INSERT INTO "Registration" VALUES (168, 6, 17, '2026-09-23 12:00', 'Attended', 'UE-6431C263');
INSERT INTO "Registration" VALUES (169, 7, 17, '2026-09-21 12:00', 'Attended', 'UE-96B975BA');
INSERT INTO "Registration" VALUES (170, 23, 17, '2026-10-02 12:00', 'Cancelled', 'UE-77FDDC76');
INSERT INTO "Registration" VALUES (171, 26, 17, '2026-09-22 12:00', 'Attended', 'UE-3D3B1482');
INSERT INTO "Registration" VALUES (172, 20, 17, '2026-09-29 12:00', 'Cancelled', 'UE-68D1175B');
INSERT INTO "Registration" VALUES (173, 16, 17, '2026-10-05 12:00', 'Attended', 'UE-00764589');
INSERT INTO "Registration" VALUES (174, 27, 17, '2026-09-23 12:00', 'Attended', 'UE-E16F8D80');
INSERT INTO "Registration" VALUES (175, 24, 17, '2026-09-24 12:00', 'Attended', 'UE-A3D661E6');
INSERT INTO "Registration" VALUES (176, 1, 17, '2026-09-17 12:00', 'Cancelled', 'UE-1923519C');
INSERT INTO "Registration" VALUES (177, 13, 17, '2026-10-05 12:00', 'Attended', 'UE-A0693240');
INSERT INTO "Registration" VALUES (178, 22, 17, '2026-09-29 12:00', 'Registered', 'UE-3DF99706');
INSERT INTO "Registration" VALUES (179, 4, 17, '2026-09-18 12:00', 'Attended', 'UE-6F4FA6B4');
INSERT INTO "Registration" VALUES (180, 12, 17, '2026-10-04 12:00', 'Cancelled', 'UE-DF2C2D00');
INSERT INTO "Registration" VALUES (181, 2, 17, '2026-10-05 12:00', 'Attended', 'UE-F0305AF9');
INSERT INTO "Registration" VALUES (182, 21, 17, '2026-09-21 12:00', 'Attended', 'UE-BA4D96A7');
INSERT INTO "Registration" VALUES (183, 25, 17, '2026-10-04 12:00', 'Registered', 'UE-A8DCEA49');
INSERT INTO "Registration" VALUES (184, 14, 18, '2026-10-13 12:00', 'Attended', 'UE-C1603DFC');
INSERT INTO "Registration" VALUES (185, 17, 18, '2026-10-26 12:00', 'Attended', 'UE-5C25611C');
INSERT INTO "Registration" VALUES (186, 2, 18, '2026-10-16 12:00', 'Attended', 'UE-7470F9AA');
INSERT INTO "Registration" VALUES (187, 5, 18, '2026-10-19 12:00', 'Attended', 'UE-586F7675');
INSERT INTO "Registration" VALUES (188, 30, 18, '2026-10-29 12:00', 'Registered', 'UE-B0D9DB1F');
INSERT INTO "Registration" VALUES (189, 11, 18, '2026-10-19 12:00', 'Attended', 'UE-9DAA1DAC');
INSERT INTO "Registration" VALUES (190, 29, 18, '2026-10-27 12:00', 'Attended', 'UE-6EC3131A');
INSERT INTO "Registration" VALUES (191, 25, 18, '2026-10-16 12:00', 'Attended', 'UE-F997EEA3');
INSERT INTO "Registration" VALUES (192, 8, 18, '2026-10-11 12:00', 'Cancelled', 'UE-AA5ADA98');
INSERT INTO "Registration" VALUES (193, 13, 18, '2026-10-11 12:00', 'Attended', 'UE-FC8C00C9');
INSERT INTO "Registration" VALUES (194, 1, 18, '2026-10-21 12:00', 'Registered', 'UE-E8C4BC89');
INSERT INTO "Registration" VALUES (195, 4, 18, '2026-10-15 12:00', 'Registered', 'UE-57BC8C6E');
INSERT INTO "Registration" VALUES (196, 9, 18, '2026-10-20 12:00', 'Attended', 'UE-519E141B');
INSERT INTO "Registration" VALUES (197, 27, 18, '2026-10-12 12:00', 'Attended', 'UE-3FCD57B8');
INSERT INTO "Registration" VALUES (198, 18, 18, '2026-10-12 12:00', 'Attended', 'UE-68BC9A5F');
INSERT INTO "Registration" VALUES (199, 19, 18, '2026-10-28 12:00', 'Registered', 'UE-28E0D920');
INSERT INTO "Registration" VALUES (200, 10, 19, '2026-10-28 12:00', 'Attended', 'UE-DA619E58');
INSERT INTO "Registration" VALUES (201, 23, 19, '2026-11-10 12:00', 'Attended', 'UE-5C5B624B');
INSERT INTO "Registration" VALUES (202, 21, 19, '2026-10-26 12:00', 'Attended', 'UE-73F24A9E');
INSERT INTO "Registration" VALUES (203, 28, 19, '2026-10-26 12:00', 'Attended', 'UE-4CB293AE');
INSERT INTO "Registration" VALUES (204, 14, 19, '2026-10-31 12:00', 'Attended', 'UE-1A7B998F');
INSERT INTO "Registration" VALUES (205, 30, 19, '2026-10-24 12:00', 'Attended', 'UE-730EC422');
INSERT INTO "Registration" VALUES (206, 6, 19, '2026-11-05 12:00', 'Attended', 'UE-24C5F965');
INSERT INTO "Registration" VALUES (207, 11, 19, '2026-10-29 12:00', 'Attended', 'UE-00C2DC08');
INSERT INTO "Registration" VALUES (208, 16, 19, '2026-11-06 12:00', 'Attended', 'UE-95C30B23');
INSERT INTO "Registration" VALUES (209, 27, 19, '2026-10-30 12:00', 'Registered', 'UE-838C05E7');
INSERT INTO "Registration" VALUES (210, 7, 19, '2026-11-04 12:00', 'Attended', 'UE-A5CB7D00');
INSERT INTO "Registration" VALUES (211, 15, 19, '2026-11-01 12:00', 'Attended', 'UE-AA7D70F7');
INSERT INTO "Registration" VALUES (212, 3, 19, '2026-10-27 12:00', 'Attended', 'UE-2ADC8BB3');
INSERT INTO "Registration" VALUES (213, 29, 19, '2026-11-01 12:00', 'Attended', 'UE-306294C7');
INSERT INTO "Registration" VALUES (214, 26, 20, '2026-09-13 12:00', 'Registered', 'UE-A81AB001');
INSERT INTO "Registration" VALUES (215, 9, 20, '2026-09-04 12:00', 'Registered', 'UE-E8F4919A');
INSERT INTO "Registration" VALUES (216, 12, 20, '2026-09-07 12:00', 'Registered', 'UE-7B736E7E');
INSERT INTO "Registration" VALUES (217, 21, 20, '2026-09-02 12:00', 'Registered', 'UE-C3CA719D');
INSERT INTO "Registration" VALUES (218, 1, 20, '2026-09-03 12:00', 'Registered', 'UE-06CE105B');
INSERT INTO "Registration" VALUES (219, 20, 20, '2026-09-15 12:00', 'Attended', 'UE-A7D8E9A6');
INSERT INTO "Registration" VALUES (220, 5, 20, '2026-09-09 12:00', 'Registered', 'UE-55F5DACE');
INSERT INTO "Registration" VALUES (221, 4, 20, '2026-09-13 12:00', 'Attended', 'UE-770A8B26');
INSERT INTO "Registration" VALUES (222, 14, 20, '2026-09-07 12:00', 'Attended', 'UE-FEC04E57');
INSERT INTO "Registration" VALUES (223, 10, 20, '2026-09-08 12:00', 'Attended', 'UE-027EB2FA');
INSERT INTO "Registration" VALUES (224, 25, 20, '2026-09-04 12:00', 'Attended', 'UE-DF436FB4');
INSERT INTO "Registration" VALUES (225, 19, 20, '2026-09-12 12:00', 'Attended', 'UE-03A332C8');
INSERT INTO "Registration" VALUES (226, 30, 20, '2026-09-12 12:00', 'Attended', 'UE-4A362113');
INSERT INTO "Registration" VALUES (227, 17, 20, '2026-09-12 12:00', 'Cancelled', 'UE-F9BF8ABB');
INSERT INTO "Registration" VALUES (228, 3, 20, '2026-09-01 12:00', 'Attended', 'UE-A24C15B7');
INSERT INTO "Registration" VALUES (229, 15, 20, '2026-09-19 12:00', 'Cancelled', 'UE-6AC27E15');
INSERT INTO "Registration" VALUES (230, 11, 20, '2026-09-10 12:00', 'Attended', 'UE-787F7263');
INSERT INTO "Registration" VALUES (231, 6, 20, '2026-09-06 12:00', 'Attended', 'UE-DC3C2CFD');
INSERT INTO "Registration" VALUES (232, 1, 21, '2026-11-18 12:00', 'Attended', 'UE-1CE4CFE8');
INSERT INTO "Registration" VALUES (233, 5, 21, '2026-11-16 12:00', 'Attended', 'UE-7FE6797E');
INSERT INTO "Registration" VALUES (234, 19, 21, '2026-11-11 12:00', 'Attended', 'UE-29BF8D3A');
INSERT INTO "Registration" VALUES (235, 26, 21, '2026-11-10 12:00', 'Attended', 'UE-5ED44901');
INSERT INTO "Registration" VALUES (236, 4, 21, '2026-11-03 12:00', 'Attended', 'UE-DD8345A0');
INSERT INTO "Registration" VALUES (237, 17, 21, '2026-11-20 12:00', 'Attended', 'UE-62F99404');
INSERT INTO "Registration" VALUES (238, 18, 21, '2026-11-09 12:00', 'Cancelled', 'UE-5451F519');
INSERT INTO "Registration" VALUES (239, 16, 21, '2026-11-16 12:00', 'Registered', 'UE-3AC12124');
INSERT INTO "Registration" VALUES (240, 20, 21, '2026-11-11 12:00', 'Attended', 'UE-B3FE966F');
INSERT INTO "Registration" VALUES (241, 27, 21, '2026-11-15 12:00', 'Attended', 'UE-95A14D5D');
INSERT INTO "Registration" VALUES (242, 25, 21, '2026-11-15 12:00', 'Attended', 'UE-6C83B304');
INSERT INTO "Registration" VALUES (243, 21, 21, '2026-11-16 12:00', 'Attended', 'UE-123F8A7E');
INSERT INTO "Registration" VALUES (244, 11, 21, '2026-11-15 12:00', 'Attended', 'UE-A15BCE03');
INSERT INTO "Registration" VALUES (245, 7, 21, '2026-11-18 12:00', 'Registered', 'UE-616F8957');
INSERT INTO "Registration" VALUES (246, 2, 21, '2026-11-07 12:00', 'Registered', 'UE-15702F39');
INSERT INTO "Registration" VALUES (247, 9, 21, '2026-11-18 12:00', 'Attended', 'UE-04669393');
INSERT INTO "Registration" VALUES (248, 15, 21, '2026-11-12 12:00', 'Registered', 'UE-BDE62B10');
INSERT INTO "Registration" VALUES (249, 24, 21, '2026-11-14 12:00', 'Attended', 'UE-7C2636BD');
INSERT INTO "Registration" VALUES (250, 22, 21, '2026-11-06 12:00', 'Cancelled', 'UE-B89ED3ED');
INSERT INTO "Registration" VALUES (251, 12, 21, '2026-11-19 12:00', 'Cancelled', 'UE-0E3C8144');

INSERT INTO "Attendance" VALUES (1, 3, '2026-11-24', '20:05', 'Present');
INSERT INTO "Attendance" VALUES (2, 68, '2026-11-24', '20:16', 'Present');
INSERT INTO "Attendance" VALUES (3, 69, '2026-11-24', '20:05', 'Present');
INSERT INTO "Attendance" VALUES (4, 70, '2026-11-24', '20:01', 'Present');
INSERT INTO "Attendance" VALUES (5, 71, '2026-11-24', '20:20', 'Present');
INSERT INTO "Attendance" VALUES (6, 73, '2026-11-24', '20:12', 'Present');
INSERT INTO "Attendance" VALUES (7, 75, '2026-11-24', '20:24', 'Present');
INSERT INTO "Attendance" VALUES (8, 76, '2026-11-24', '20:22', 'Present');
INSERT INTO "Attendance" VALUES (9, 77, '2026-11-24', '20:01', 'Present');
INSERT INTO "Attendance" VALUES (10, 78, '2026-10-21', '13:25', 'Present');
INSERT INTO "Attendance" VALUES (11, 79, '2026-10-21', '13:00', 'Present');
INSERT INTO "Attendance" VALUES (12, 81, '2026-10-21', '13:13', 'Present');
INSERT INTO "Attendance" VALUES (13, 83, '2026-10-21', '13:14', 'Present');
INSERT INTO "Attendance" VALUES (14, 84, '2026-10-21', '13:05', 'Present');
INSERT INTO "Attendance" VALUES (15, 85, '2026-10-21', '13:04', 'Present');
INSERT INTO "Attendance" VALUES (16, 86, '2026-10-21', '13:20', 'Present');
INSERT INTO "Attendance" VALUES (17, 87, '2026-10-21', '13:03', 'Present');
INSERT INTO "Attendance" VALUES (18, 88, '2026-10-21', '13:01', 'Present');
INSERT INTO "Attendance" VALUES (19, 89, '2026-10-21', '13:10', 'Present');
INSERT INTO "Attendance" VALUES (20, 90, '2026-10-21', '13:03', 'Present');
INSERT INTO "Attendance" VALUES (21, 91, '2026-10-21', '13:23', 'Present');
INSERT INTO "Attendance" VALUES (22, 92, '2026-10-21', '13:03', 'Present');
INSERT INTO "Attendance" VALUES (23, 96, '2026-10-21', '13:22', 'Present');
INSERT INTO "Attendance" VALUES (24, 98, '2026-10-21', '13:16', 'Present');
INSERT INTO "Attendance" VALUES (25, 99, '2026-10-21', '13:20', 'Present');
INSERT INTO "Attendance" VALUES (26, 104, '2026-11-05', '11:10', 'Present');
INSERT INTO "Attendance" VALUES (27, 106, '2026-11-05', '11:01', 'Present');
INSERT INTO "Attendance" VALUES (28, 107, '2026-11-05', '11:11', 'Present');
INSERT INTO "Attendance" VALUES (29, 108, '2026-11-05', '11:10', 'Present');
INSERT INTO "Attendance" VALUES (30, 112, '2026-11-05', '11:14', 'Present');
INSERT INTO "Attendance" VALUES (31, 115, '2026-11-05', '11:05', 'Present');
INSERT INTO "Attendance" VALUES (32, 116, '2026-11-05', '11:02', 'Present');
INSERT INTO "Attendance" VALUES (33, 119, '2026-11-05', '11:03', 'Present');
INSERT INTO "Attendance" VALUES (34, 120, '2026-11-05', '11:15', 'Present');
INSERT INTO "Attendance" VALUES (35, 121, '2026-11-05', '11:00', 'Present');
INSERT INTO "Attendance" VALUES (36, 123, '2026-11-05', '11:03', 'Present');
INSERT INTO "Attendance" VALUES (37, 125, '2026-11-05', '11:01', 'Present');
INSERT INTO "Attendance" VALUES (38, 126, '2026-11-05', '11:06', 'Present');
INSERT INTO "Attendance" VALUES (39, 127, '2026-11-05', '11:05', 'Present');
INSERT INTO "Attendance" VALUES (40, 129, '2026-11-05', '11:03', 'Present');
INSERT INTO "Attendance" VALUES (41, 132, '2026-11-18', '10:00', 'Present');
INSERT INTO "Attendance" VALUES (42, 133, '2026-11-18', '10:20', 'Present');
INSERT INTO "Attendance" VALUES (43, 134, '2026-11-18', '10:22', 'Present');
INSERT INTO "Attendance" VALUES (44, 135, '2026-11-18', '10:18', 'Present');
INSERT INTO "Attendance" VALUES (45, 136, '2026-11-18', '10:24', 'Present');
INSERT INTO "Attendance" VALUES (46, 137, '2026-11-18', '10:20', 'Present');
INSERT INTO "Attendance" VALUES (47, 139, '2026-11-18', '10:18', 'Present');
INSERT INTO "Attendance" VALUES (48, 140, '2026-11-18', '10:11', 'Present');
INSERT INTO "Attendance" VALUES (49, 141, '2026-11-18', '10:18', 'Present');
INSERT INTO "Attendance" VALUES (50, 142, '2026-11-18', '10:23', 'Present');
INSERT INTO "Attendance" VALUES (51, 143, '2026-11-18', '10:07', 'Present');
INSERT INTO "Attendance" VALUES (52, 144, '2026-11-18', '10:24', 'Present');
INSERT INTO "Attendance" VALUES (53, 147, '2026-11-18', '10:00', 'Present');
INSERT INTO "Attendance" VALUES (54, 148, '2026-11-18', '10:00', 'Present');
INSERT INTO "Attendance" VALUES (55, 149, '2026-11-18', '10:24', 'Present');
INSERT INTO "Attendance" VALUES (56, 150, '2026-11-18', '10:03', 'Present');
INSERT INTO "Attendance" VALUES (57, 151, '2026-11-18', '10:09', 'Present');
INSERT INTO "Attendance" VALUES (58, 152, '2026-11-18', '10:10', 'Present');
INSERT INTO "Attendance" VALUES (59, 153, '2026-11-18', '10:10', 'Present');
INSERT INTO "Attendance" VALUES (60, 154, '2026-11-18', '10:16', 'Present');
INSERT INTO "Attendance" VALUES (61, 155, '2026-11-18', '10:14', 'Present');
INSERT INTO "Attendance" VALUES (62, 159, '2026-11-18', '10:18', 'Present');
INSERT INTO "Attendance" VALUES (63, 160, '2026-11-18', '10:22', 'Present');
INSERT INTO "Attendance" VALUES (64, 161, '2026-11-18', '10:05', 'Present');
INSERT INTO "Attendance" VALUES (65, 164, '2026-10-06', '09:17', 'Present');
INSERT INTO "Attendance" VALUES (66, 166, '2026-10-06', '09:01', 'Present');
INSERT INTO "Attendance" VALUES (67, 168, '2026-10-06', '09:24', 'Present');
INSERT INTO "Attendance" VALUES (68, 169, '2026-10-06', '09:02', 'Present');
INSERT INTO "Attendance" VALUES (69, 171, '2026-10-06', '09:17', 'Present');
INSERT INTO "Attendance" VALUES (70, 173, '2026-10-06', '09:17', 'Present');
INSERT INTO "Attendance" VALUES (71, 174, '2026-10-06', '09:02', 'Present');
INSERT INTO "Attendance" VALUES (72, 175, '2026-10-06', '09:07', 'Present');
INSERT INTO "Attendance" VALUES (73, 177, '2026-10-06', '09:08', 'Present');
INSERT INTO "Attendance" VALUES (74, 179, '2026-10-06', '09:08', 'Present');
INSERT INTO "Attendance" VALUES (75, 181, '2026-10-06', '09:04', 'Present');
INSERT INTO "Attendance" VALUES (76, 182, '2026-10-06', '09:09', 'Present');
INSERT INTO "Attendance" VALUES (77, 184, '2026-10-31', '16:14', 'Present');
INSERT INTO "Attendance" VALUES (78, 185, '2026-10-31', '16:12', 'Present');
INSERT INTO "Attendance" VALUES (79, 186, '2026-10-31', '16:01', 'Present');
INSERT INTO "Attendance" VALUES (80, 187, '2026-10-31', '16:25', 'Present');
INSERT INTO "Attendance" VALUES (81, 189, '2026-10-31', '16:22', 'Present');
INSERT INTO "Attendance" VALUES (82, 190, '2026-10-31', '16:04', 'Present');
INSERT INTO "Attendance" VALUES (83, 191, '2026-10-31', '16:10', 'Present');
INSERT INTO "Attendance" VALUES (84, 193, '2026-10-31', '16:12', 'Present');
INSERT INTO "Attendance" VALUES (85, 196, '2026-10-31', '16:17', 'Present');
INSERT INTO "Attendance" VALUES (86, 197, '2026-10-31', '16:10', 'Present');
INSERT INTO "Attendance" VALUES (87, 198, '2026-10-31', '16:01', 'Present');
INSERT INTO "Attendance" VALUES (88, 200, '2026-11-12', '14:12', 'Present');
INSERT INTO "Attendance" VALUES (89, 201, '2026-11-12', '14:18', 'Present');
INSERT INTO "Attendance" VALUES (90, 202, '2026-11-12', '14:20', 'Present');
INSERT INTO "Attendance" VALUES (91, 203, '2026-11-12', '14:15', 'Present');
INSERT INTO "Attendance" VALUES (92, 204, '2026-11-12', '14:05', 'Present');
INSERT INTO "Attendance" VALUES (93, 205, '2026-11-12', '14:16', 'Present');
INSERT INTO "Attendance" VALUES (94, 206, '2026-11-12', '14:18', 'Present');
INSERT INTO "Attendance" VALUES (95, 207, '2026-11-12', '14:02', 'Present');
INSERT INTO "Attendance" VALUES (96, 208, '2026-11-12', '14:21', 'Present');
INSERT INTO "Attendance" VALUES (97, 210, '2026-11-12', '14:20', 'Present');
INSERT INTO "Attendance" VALUES (98, 211, '2026-11-12', '14:14', 'Present');
INSERT INTO "Attendance" VALUES (99, 212, '2026-11-12', '14:03', 'Present');
INSERT INTO "Attendance" VALUES (100, 213, '2026-11-12', '14:13', 'Present');
INSERT INTO "Attendance" VALUES (101, 219, '2026-09-21', '09:06', 'Present');
INSERT INTO "Attendance" VALUES (102, 221, '2026-09-21', '09:10', 'Present');
INSERT INTO "Attendance" VALUES (103, 222, '2026-09-21', '09:18', 'Present');
INSERT INTO "Attendance" VALUES (104, 223, '2026-09-21', '09:20', 'Present');
INSERT INTO "Attendance" VALUES (105, 224, '2026-09-21', '09:20', 'Present');
INSERT INTO "Attendance" VALUES (106, 225, '2026-09-21', '09:25', 'Present');
INSERT INTO "Attendance" VALUES (107, 226, '2026-09-21', '09:16', 'Present');
INSERT INTO "Attendance" VALUES (108, 228, '2026-09-21', '09:15', 'Present');
INSERT INTO "Attendance" VALUES (109, 230, '2026-09-21', '09:05', 'Present');
INSERT INTO "Attendance" VALUES (110, 231, '2026-09-21', '09:21', 'Present');
INSERT INTO "Attendance" VALUES (111, 232, '2026-11-22', '18:07', 'Present');
INSERT INTO "Attendance" VALUES (112, 233, '2026-11-22', '18:00', 'Present');
INSERT INTO "Attendance" VALUES (113, 234, '2026-11-22', '18:02', 'Present');
INSERT INTO "Attendance" VALUES (114, 235, '2026-11-22', '18:10', 'Present');
INSERT INTO "Attendance" VALUES (115, 236, '2026-11-22', '18:22', 'Present');
INSERT INTO "Attendance" VALUES (116, 237, '2026-11-22', '18:07', 'Present');
INSERT INTO "Attendance" VALUES (117, 240, '2026-11-22', '18:13', 'Present');
INSERT INTO "Attendance" VALUES (118, 241, '2026-11-22', '18:23', 'Present');
INSERT INTO "Attendance" VALUES (119, 242, '2026-11-22', '18:07', 'Present');
INSERT INTO "Attendance" VALUES (120, 243, '2026-11-22', '18:20', 'Present');
INSERT INTO "Attendance" VALUES (121, 244, '2026-11-22', '18:06', 'Present');
INSERT INTO "Attendance" VALUES (122, 247, '2026-11-22', '18:07', 'Present');
INSERT INTO "Attendance" VALUES (123, 249, '2026-11-22', '18:25', 'Present');

INSERT INTO "Review" VALUES (1, 27, 13, NULL, 3, 'Well organised and on time.', '2026-11-24');
INSERT INTO "Review" VALUES (2, 8, 13, NULL, 5, 'Well organised and on time.', '2026-11-24');
INSERT INTO "Review" VALUES (3, 28, 13, NULL, 3, 'Great networking chance.', '2026-11-24');
INSERT INTO "Review" VALUES (4, 30, 13, NULL, 5, 'Nice event, I would attend again.', '2026-11-24');
INSERT INTO "Review" VALUES (5, 12, 14, NULL, 3, 'Good speakers, the hall was full.', '2026-10-21');
INSERT INTO "Review" VALUES (6, 3, 14, NULL, 4, 'Good speakers, the hall was full.', '2026-10-21');
INSERT INTO "Review" VALUES (7, 24, 14, NULL, 5, 'Nice event, I would attend again.', '2026-10-21');
INSERT INTO "Review" VALUES (8, 25, 14, NULL, 4, 'Great networking chance.', '2026-10-21');
INSERT INTO "Review" VALUES (9, 6, 14, NULL, 5, 'Good speakers, the hall was full.', '2026-10-21');
INSERT INTO "Review" VALUES (10, 18, 14, NULL, 3, 'Very useful, I learned a lot.', '2026-10-21');
INSERT INTO "Review" VALUES (11, 28, 15, NULL, 5, 'Great networking chance.', '2026-11-05');
INSERT INTO "Review" VALUES (12, 24, 15, NULL, 5, 'Well organised and on time.', '2026-11-05');
INSERT INTO "Review" VALUES (13, 13, 15, NULL, 5, 'Interesting topics but it started late.', '2026-11-05');
INSERT INTO "Review" VALUES (14, 9, 15, NULL, 4, 'Very useful, I learned a lot.', '2026-11-05');
INSERT INTO "Review" VALUES (15, 2, 15, NULL, 3, 'Very useful, I learned a lot.', '2026-11-05');
INSERT INTO "Review" VALUES (16, 14, 15, NULL, 4, 'Nice event, I would attend again.', '2026-11-05');
INSERT INTO "Review" VALUES (17, 26, 15, NULL, 4, 'Very useful, I learned a lot.', '2026-11-05');
INSERT INTO "Review" VALUES (18, 27, 16, NULL, 4, 'Well organised and on time.', '2026-11-18');
INSERT INTO "Review" VALUES (19, 30, 16, NULL, 4, 'Great networking chance.', '2026-11-18');
INSERT INTO "Review" VALUES (20, 23, 16, NULL, 5, 'Good speakers, the hall was full.', '2026-11-18');
INSERT INTO "Review" VALUES (21, 5, 16, NULL, 4, 'Very useful, I learned a lot.', '2026-11-18');
INSERT INTO "Review" VALUES (22, 14, 16, NULL, 4, 'Nice event, I would attend again.', '2026-11-18');
INSERT INTO "Review" VALUES (23, 20, 16, NULL, 5, 'Very useful, I learned a lot.', '2026-11-18');
INSERT INTO "Review" VALUES (24, 19, 16, NULL, 3, 'Interesting topics but it started late.', '2026-11-18');
INSERT INTO "Review" VALUES (25, 15, 17, NULL, 3, 'Interesting topics but it started late.', '2026-10-06');
INSERT INTO "Review" VALUES (26, 17, 17, NULL, 4, 'Very useful, I learned a lot.', '2026-10-06');
INSERT INTO "Review" VALUES (27, 26, 17, NULL, 5, 'Good speakers, the hall was full.', '2026-10-06');
INSERT INTO "Review" VALUES (28, 24, 17, NULL, 5, 'Well organised and on time.', '2026-10-06');
INSERT INTO "Review" VALUES (29, 2, 17, NULL, 5, 'Very useful, I learned a lot.', '2026-10-06');
INSERT INTO "Review" VALUES (30, 21, 17, NULL, 5, 'Well organised and on time.', '2026-10-06');
INSERT INTO "Review" VALUES (31, 14, 18, NULL, 5, 'Very useful, I learned a lot.', '2026-10-31');
INSERT INTO "Review" VALUES (32, 11, 18, NULL, 5, 'Good speakers, the hall was full.', '2026-10-31');
INSERT INTO "Review" VALUES (33, 29, 18, NULL, 5, 'Interesting topics but it started late.', '2026-10-31');
INSERT INTO "Review" VALUES (34, 13, 18, NULL, 3, 'Nice event, I would attend again.', '2026-10-31');
INSERT INTO "Review" VALUES (35, 10, 19, NULL, 4, 'Interesting topics but it started late.', '2026-11-12');
INSERT INTO "Review" VALUES (36, 14, 19, NULL, 4, 'Interesting topics but it started late.', '2026-11-12');
INSERT INTO "Review" VALUES (37, 30, 19, NULL, 4, 'Great networking chance.', '2026-11-12');
INSERT INTO "Review" VALUES (38, 6, 19, NULL, 3, 'Great networking chance.', '2026-11-12');
INSERT INTO "Review" VALUES (39, 7, 19, NULL, 4, 'Well organised and on time.', '2026-11-12');
INSERT INTO "Review" VALUES (40, 29, 19, NULL, 4, 'Very useful, I learned a lot.', '2026-11-12');
INSERT INTO "Review" VALUES (41, 25, 20, NULL, 3, 'Good speakers, the hall was full.', '2026-09-21');
INSERT INTO "Review" VALUES (42, 3, 20, NULL, 4, 'Well organised and on time.', '2026-09-21');
INSERT INTO "Review" VALUES (43, 11, 20, NULL, 3, 'Well organised and on time.', '2026-09-21');
INSERT INTO "Review" VALUES (44, 5, 21, NULL, 5, 'Great networking chance.', '2026-11-22');
INSERT INTO "Review" VALUES (45, 27, 21, NULL, 4, 'Very useful, I learned a lot.', '2026-11-22');
INSERT INTO "Review" VALUES (46, 21, 21, NULL, 4, 'Good speakers, the hall was full.', '2026-11-22');
INSERT INTO "Review" VALUES (47, 11, 21, NULL, 4, 'Very useful, I learned a lot.', '2026-11-22');
INSERT INTO "Review" VALUES (48, 9, 21, NULL, 4, 'Very useful, I learned a lot.', '2026-11-22');
INSERT INTO "Review" VALUES (49, 1, 13, NULL, 5, 'Great selection of films and the Q&A was the best part. Would go again.', '2026-11-25');
INSERT INTO "Review" VALUES (50, 4, 13, NULL, 4, 'Well organised. The hall got a bit crowded near the end.', '2026-11-25');
INSERT INTO "Review" VALUES (51, 2, 1, NULL, NULL, 'Can students from different universities be in the same team?', '2026-11-28 18:40');
INSERT INTO "Review" VALUES (52, 3, 1, NULL, NULL, 'Is food provided during the 24 hours or should we bring our own?', '2026-11-29 21:15');
INSERT INTO "Review" VALUES (53, 1, 1, NULL, NULL, 'Really excited for this one. Looking for a teammate who knows Python!', '2026-11-30 09:05');
INSERT INTO "Review" VALUES (54, 6, 2, NULL, NULL, 'Will the course use Excel 365 or is 2019 enough?', '2026-11-29 14:20');
INSERT INTO "Review" VALUES (55, 2, 2, NULL, NULL, 'Is there a recording for students who miss the second hour?', '2026-11-30 10:30');
INSERT INTO "Review" VALUES (56, 1, 9, NULL, NULL, 'Is there a dress code for the networking night?', '2026-11-29 16:45');
INSERT INTO "Review" VALUES (57, 5, 7, NULL, NULL, 'Will the CTF challenge be individual or in teams?', '2026-11-27 11:00');
INSERT INTO "Review" VALUES (58, 1, 13, NULL, NULL, 'Thank you for organising this, the Q&A with the director was amazing.', '2026-11-25 23:10');
