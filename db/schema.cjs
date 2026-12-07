const {sqliteTable, text, integer, primaryKey} = require("drizzle-orm/sqlite-core");
exports.feedbackReceipts = sqliteTable("feedback_receipts", {
  visitor:text("visitor").notNull(),
  requestId:text("request_id").notNull(),
  cardId:text("card_id").notNull(),
  fingerprint:text("fingerprint").notNull(),
  issueNumber:integer("issue_number"),
  createdAt:integer("created_at").notNull()
}, t => [primaryKey({columns:[t.visitor,t.requestId]})]);
