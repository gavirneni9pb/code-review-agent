# Source: adeyosemanputra/pygoat (OWASP-style intentionally-vulnerable Django training app)
# https://github.com/adeyosemanputra/pygoat/blob/master/introduction/views.py
# Excerpted for the code-review-agent demo: SQL injection, insecure deserialization,
# command injection / eval, and weak crypto lab views. Used for defensive security
# education only — do not deploy.

import base64
import pickle
import re
import subprocess
from dataclasses import dataclass
from hashlib import md5

from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt

from .models import CF_user, login

#***************** SQL INJECTION ***************************************************************#

def sql_lab(request):
    if request.user.is_authenticated:

        name = request.POST.get('name')

        password = request.POST.get('pass')

        if name:

            if login.objects.filter(user=name):

                sql_query = "SELECT * FROM introduction_login WHERE user='" + name + "' AND password='" + password + "'"
                print(sql_query)
                try:
                    print("\nin try\n")
                    val = login.objects.raw(sql_query)
                except:
                    print("\nin except\n")
                    return render(
                        request,
                        'Lab/SQL/sql_lab.html',
                        {
                            "wrongpass": password,
                            "sql_error": sql_query
                        })

                if val:
                    user = val[0].user
                    return render(request, 'Lab/SQL/sql_lab.html', {"user1": user})
                else:
                    return render(
                        request,
                        'Lab/SQL/sql_lab.html',
                        {
                            "wrongpass": password,
                            "sql_error": sql_query
                        })
            else:
                return render(request, 'Lab/SQL/sql_lab.html', {"no": "User not found"})
        else:
            return render(request, 'Lab/SQL/sql_lab.html')
    else:
        return redirect('login')

#***************** INSECURE DESERIALIZATION***************************************************************#

@dataclass
class TestUser:
    admin: int = 0
pickled_user = pickle.dumps(TestUser())
encoded_user = base64.b64encode(pickled_user)

def insec_des_lab(request):
    if request.user.is_authenticated:
        response = render(request, 'Lab/insec_des/insec_des_lab.html', {"message": "Only Admins can see this page"})
        token = request.COOKIES.get('token')
        if token == None:
            token = encoded_user
            response.set_cookie(key='token', value=token.decode('utf-8'))
        else:
            token = base64.b64decode(token)
            admin = pickle.loads(token)
            if admin.admin == 1:
                response = render(request, 'Lab/insec_des/insec_des_lab.html', {"message": "Welcome Admin, SECRETKEY:ADMIN123"})
                return response

        return response
    else:
        return redirect('login')

#******************************************COMMAND INJECTION**************************************************#

@csrf_exempt
def cmd_lab(request):
    if request.user.is_authenticated:
        if(request.method == "POST"):
            domain = request.POST.get('domain')
            # Remove all common protocols (case-insensitive) and www prefix
            domain = re.sub(r'^(?:(https?|ftp)://)?(?:www\.)?', '', domain, flags=re.IGNORECASE)
            os = request.POST.get('os')
            print(os)
            if(os == 'win'):
                command = "nslookup {}".format(domain)
            else:
                command = "dig {}".format(domain)

            try:
                process = subprocess.Popen(
                    command,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE)
                stdout, stderr = process.communicate()
                data = stdout.decode('utf-8')
                stderr = stderr.decode('utf-8')
                output = data + stderr
                print(data + stderr)
            except:
                output = "Something went wrong"
                return render(request, 'Lab/CMD/cmd_lab.html', {"output": output})
            print(output)
            return render(request, 'Lab/CMD/cmd_lab.html', {"output": output})
        else:
            return render(request, 'Lab/CMD/cmd_lab.html')
    else:
        return redirect('login')

@csrf_exempt
def cmd_lab2(request):
    if request.user.is_authenticated:
        if (request.method == "POST"):
            val = request.POST.get('val')

            print(val)
            try:
                output = eval(val)
            except:
                output = "Something went wrong"
                return render(request, 'Lab/CMD/cmd_lab2.html', {"output": output})
            print("Output = ", output)
            return render(request, 'Lab/CMD/cmd_lab2.html', {"output": output})
        else:
            return render(request, 'Lab/CMD/cmd_lab2.html')
    else:
        return redirect('login')

#******************************************WEAK CRYPTO**************************************************#

def crypto_failure_lab(request):
    if request.user.is_authenticated:
        if request.method == "GET":
            return render(request, "Lab_2021/A2_Crypto_failur/crypto_failure_lab.html")
        elif request.method == "POST":
            username = request.POST["username"]
            password = request.POST["password"]
            try:
                password = md5(password.encode()).hexdigest()
                user = CF_user.objects.filter(username=username, password=password).first()
                return render(request, "Lab_2021/A2_Crypto_failur/crypto_failure_lab.html", {"user": user, "success": True, "failure": False})
            except Exception as e:
                return render(request, "Lab_2021/A2_Crypto_failur/crypto_failure_lab.html", {"success": False, "failure": True})
    else:
        return redirect('login')
