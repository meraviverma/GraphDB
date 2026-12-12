ALTER DATABASE agedb SET search_path = ag_catalog, "$user", public;

SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[]->(x)<-[]-(b:Person)
  WHERE a.member_id < b.member_id
    AND label(x) IN ['Phone', 'Email', 'Address']
    AND a.dob = b.dob
  WITH DISTINCT a.member_id AS aid, b.member_id AS bid
  MATCH (p1:Person {member_id: aid}), (p2:Person {member_id: bid})
  MERGE (p1)-[:SAME_AS {rule:'shared_identifier_and_dob'}]->(p2)
  RETURN p1.name, p2.name
$$) AS (person1 agtype, person2 agtype);

SELECT * FROM cypher('member360', $$
  MATCH (a:Person)-[]->(x)<-[]-(b:Person)
  WHERE a.member_id < b.member_id
    AND label(x) IN ['Phone', 'Email', 'Address']
    AND a.dob = b.dob
  WITH DISTINCT a.member_id AS aid, b.member_id AS bid
  MATCH (p1:Person {member_id: aid}), (p2:Person {member_id: bid})
  MERGE (p1)-[:SAME_AS {rule:'shared_identifier_and_dob'}]->(p2)
  RETURN p1.name, p2.name
$$) AS (person1 agtype, person2 agtype);

SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:SAME_AS*0..5]-(q:Person)
  WITH p.member_id AS pid, min(q.member_id) AS root
  MATCH (person:Person {member_id: pid})
  MERGE (e:Entity {entity_id: root})
  MERGE (person)-[:RESOLVES_TO]->(e)
  RETURN root, pid
$$) AS (entity agtype, member_id agtype);

SELECT * FROM cypher('member360', $$
  MATCH (p:Person)-[:RESOLVES_TO]->(e:Entity)
  RETURN e.entity_id, count(p), collect(p.name)
$$) AS (entity agtype, records agtype, names agtype);