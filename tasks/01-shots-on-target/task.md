# Issue: "Shots on target" is wrong on the dashboard

**Type:** bug

After the full replay of the 2022 final, the dashboard says:

- Argentina: 20 shots, **3 on target**
- France: 10 shots, **3 on target**

The official match stats say Argentina had **10** shots on target and France **5**.
Total shots are correct. Only "on target" is wrong.

A shot counts as "on target" if it is a goal or the goalkeeper saved it.

Fix it without breaking anything else. The repo's own tests must still pass.
Run them with: `python3 -m unittest discover -s tests`
