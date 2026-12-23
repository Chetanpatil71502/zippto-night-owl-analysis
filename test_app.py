from streamlit.testing.v1 import AppTest
a=AppTest.from_file("app.py",default_timeout=60).run()
assert not a.exception
print(ascii([m.value for m in a.metric]))
for box,value in zip(a.sidebar.selectbox,['Hyderabad','Night','8','control']): box.set_value(value)
a.run()
assert not a.exception
print(ascii([m.value for m in a.metric]))
assert a.metric[0].value=='287' and a.metric[3].value.endswith('-45.07')
