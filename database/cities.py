# uni_id: (city, tier)  tier M = major/capital city, D = mid-size city, S = small university town
# Filled from general knowledge; the team should spot-check.
CITY = {
1:("Tel Aviv","M"),2:("Haifa","D"),3:("Jerusalem","M"),4:("Vladivostok","D"),5:("Saint Petersburg","M"),6:("Novosibirsk","D"),7:("Yekaterinburg","D"),
8:("Kingston","S"),9:("Saskatoon","S"),10:("Toronto","M"),11:("Waterloo","S"),12:("Montréal","M"),13:("Budapest","M"),14:("Pécs","S"),15:("Cape Town","M"),
16:("Jakarta","M"),17:("Semarang","D"),18:("Medan","D"),19:("Surabaya","D"),20:("Bandung","D"),21:("Yogyakarta","D"),22:("Depok","M"),23:("Batam","D"),
24:("Noida","D"),25:("Chennai","M"),26:("Rajpura","S"),27:("Kozhikode","S"),28:("Bengaluru","M"),29:("Mumbai","M"),30:("Guwahati","D"),31:("Chennai","M"),
32:("Kanpur","D"),33:("Roorkee","S"),34:("Kharagpur","S"),35:("Bengaluru","M"),36:("New Delhi","M"),37:("Sonipat","S"),38:("Chennai","M"),39:("New Delhi","M"),40:("Hyderabad","M"),
41:("Quito","M"),42:("Astana","M"),43:("San José","M"),44:("Ankara","M"),45:("Istanbul","M"),46:("Istanbul","M"),47:("Bagamoyo","S"),48:("Monterrey","M"),49:("Mexico City","M"),
50:("Kufstein","S"),51:("Kathmandu","M"),52:("São Paulo","M"),53:("Hamburg","M"),54:("Karlsruhe","D"),55:("Jena","S"),56:("Aachen","D"),57:("Munich","M"),58:("Darmstadt","D"),
59:("Dresden","D"),60:("Jena","S"),61:("Stuttgart","D"),62:("Braunschweig","D"),63:("Tübingen","S"),64:("Berlin","M"),65:("Riga","M"),66:("Oslo","M"),67:("Prague","M"),
68:("Prague","M"),69:("Brno","D"),70:("Prague","M"),71:("Pardubice","S"),72:("České Budějovice","S"),73:("Ljubljana","M"),74:("Singapore","M"),75:("Singapore","M"),76:("Singapore","M"),
77:("Chiba","D"),78:("Higashi-Hiroshima","S"),79:("Sapporo","D"),80:("Kanazawa","S"),81:("Tokyo","M"),82:("Kobe","D"),83:("Kumamoto","S"),84:("Kyoto","D"),85:("Fukuoka","D"),
86:("Nagoya","D"),87:("Nagoya","D"),88:("Osaka","M"),89:("Osaka","M"),90:("Tokyo","M"),91:("Sendai","D"),92:("Tokyo","M"),93:("Tokyo","M"),94:("Tsukuba","S"),95:("Tokyo","M"),
96:("Yokohama","D"),97:("Valparaíso","D"),98:("Valparaíso","D"),99:("Valparaíso","D"),100:("Bandar Seri Begawan","M"),101:("Gif-sur-Yvette","D"),102:("Lyon","D"),103:("Lyon","D"),
104:("Gif-sur-Yvette","D"),105:("Nantes","D"),106:("Toulouse","D"),107:("Lyon","D"),108:("Rennes","D"),109:("Lyon","D"),110:("Nancy","S"),111:("Reims","S"),112:("Paris","M"),
113:("Bordeaux","D"),114:("Nice","D"),115:("Paris","M"),116:("Saint-Denis","M"),117:("Troyes","S"),118:("Grenoble","D"),119:("Marne-la-Vallée","D"),120:("Poznań","D"),
121:("Kraków","D"),122:("Poznań","D"),123:("Bangkok","M"),124:("Khon Kaen","S"),125:("Bangkok","M"),126:("Bangkok","M"),127:("Bangkok","M"),128:("Nakhon Pathom","D"),
129:("Hat Yai","S"),130:("Bangkok","M"),131:("Melbourne","M"),133:("Newcastle","D"),134:("Wollongong","D"),136:("Kyiv","M"),137:("Gothenburg","D"),138:("Linköping","S"),
139:("Lund","S"),140:("Neuchâtel","S"),141:("Zurich","M"),142:("Kuwait City","M"),143:("Lima","M"),144:("Kaunas","D"),145:("Vilnius","M"),147:("Cleveland","D"),
148:("Newark","D"),149:("Stony Brook","S"),150:("Albuquerque","D"),151:("Berkeley","M"),152:("Davis","S"),153:("Houston","M"),154:("Urbana-Champaign","S"),
158:("Padua","D"),159:("Naples","M"),160:("Siena","S"),161:("Turin","D"),162:("Udine","S"),163:("Venice","D"),164:("Helsinki","M"),165:("Lancaster","S"),167:("Liverpool","D"),
168:("St Andrews","S"),169:("Rotterdam","D"),170:("Groningen","D"),171:("Manila","M"),172:("Manila","M"),173:("Manila","M"),174:("Quezon City","M"),175:("Los Baños","S"),
176:("Ulaanbaatar","M"),177:("Ulaanbaatar","M"),178:("Madrid","M"),179:("Valencia","D"),180:("Seville","D"),181:("Madrid","M"),182:("Málaga","D"),183:("Zaragoza","D"),
184:("Bilbao","D"),185:("Nicosia","M"),186:("Ho Chi Minh City","M"),187:("Ho Chi Minh City","M"),188:("Ho Chi Minh City","M"),189:("Buenos Aires","M"),190:("Jeonju","S"),
191:("Seoul","M"),192:("Seoul","M"),193:("Seoul","M"),194:("Daejeon","D"),195:("Seoul","M"),196:("Seoul","M"),197:("Daegu","D"),198:("Pohang","S"),199:("Busan","D"),
200:("Seoul","M"),201:("Seoul","M"),202:("Seoul","M"),203:("Seoul","M"),204:("Seoul","M"),205:("Bangi","S"),206:("Seri Iskandar","S"),207:("Kampar","S"),208:("Kuala Lumpur","M"),209:("Johor Bahru","D"),
}
# Multipliers applied to the country base (food, transport, rent). Estimates, not measured prices.
TIER = {"M": {"name":"Major city","food":1.08,"transport":1.10,"rent":1.20},
        "D": {"name":"Mid-size city","food":1.00,"transport":1.00,"rent":1.00},
        "S": {"name":"Small university town","food":0.93,"transport":0.85,"rent":0.80}}
