CREATE TABLE `feedback_receipts` (
	`visitor` text NOT NULL,
	`request_id` text NOT NULL,
	`card_id` text NOT NULL,
	`fingerprint` text NOT NULL,
	`issue_number` integer,
	`created_at` integer NOT NULL,
	PRIMARY KEY(`visitor`, `request_id`)
);
