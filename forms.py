from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, SelectField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length, Regexp

MONTHS = [
    ("January","January"), ("February","February"), ("March","March"),
    ("April","April"), ("May","May"), ("June","June"),
    ("July","July"), ("August","August"), ("September","September"),
    ("October","October"), ("November","November"), ("December","December"),
]

class DonateForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    phone = StringField("Phone", validators=[
        DataRequired(),
        Regexp(r"^[6-9]\d{9}$", message="Enter 10-digit Indian mobile starting 6/7/8/9")
    ])
    month = SelectField("Month", choices=MONTHS, validators=[DataRequired()])
    year  = StringField("Year", validators=[DataRequired(), Regexp(r"^\d{4}$")])
    amount = DecimalField("Amount (₹)", places=2, rounding=None, validators=[DataRequired()])
    submit = SubmitField("Donate")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")
