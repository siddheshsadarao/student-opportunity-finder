import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PGlite } from '@electric-sql/pglite';
import { balancedFeedCte, balancedFeedOrder } from '../src/utils/balancedFeed.js';

test('feed balances categories, providers and employers before stable pagination', async () => {
  const db = new PGlite();
  try {
    await db.exec(`CREATE TABLE categories(id INT PRIMARY KEY);
      CREATE TABLE opportunities(id INT PRIMARY KEY,category_id INT,source TEXT,organization TEXT,is_external BOOLEAN,deadline DATE);
      INSERT INTO categories VALUES (1),(2),(3);
      INSERT INTO opportunities SELECT i,1,'unstop','Same host',TRUE,'2027-01-01' FROM generate_series(1,30) i;
      INSERT INTO opportunities VALUES
        (31,1,'devpost','Other host',TRUE,'2027-02-01'),
        (32,2,'greenhouse','Company A',TRUE,NULL),
        (33,2,'greenhouse','Company A',TRUE,NULL),
        (34,2,'greenhouse','Company B',TRUE,NULL),
        (35,3,'ashby','Company C',TRUE,NULL);`);
    const run = (where = '', params = []) => db.query(`${balancedFeedCte(where)}
      SELECT o.*,feed.category_round,feed.provider_round FROM opportunities o
      JOIN feed_rounds feed ON feed.id=o.id ORDER BY ${balancedFeedOrder}`, params);
    const all = (await run()).rows;
    assert.equal(new Set(all.slice(0,3).map(row => row.category_id)).size,3);
    const hacks = all.filter(row => row.category_id === 1);
    assert.deepEqual(hacks.slice(0,2).map(row => row.source), ['unstop','devpost']);
    const jobs = all.filter(row => row.category_id === 2);
    assert.equal(new Set(jobs.slice(0,2).map(row => row.organization)).size,2);
    const filtered = (await run('WHERE c.id=$1', [2])).rows;
    assert.equal(filtered.length,3);
    const page = await db.query(`${balancedFeedCte('')} SELECT o.id FROM opportunities o
      JOIN feed_rounds feed ON feed.id=o.id ORDER BY ${balancedFeedOrder} LIMIT 12 OFFSET 12`);
    assert.deepEqual(page.rows.map(row => row.id), all.slice(12,24).map(row => row.id));
    assert.equal(new Set(all.map(row => row.id)).size,35);
  } finally { await db.close(); }
});
