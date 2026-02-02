Duca Andrei-Rares
342C3

TEMA 2 - RPI/GPIO Internet of Trees

Tema implementeaza un firmware IoT pentru Raspberry Pi emulat in QEMU care 
controleaza luminitele de brad prin GPIO si expune o interfata web pentru 
vizualizare si control.

Structura proiectului:

1. Buildroot 2024.11
   - Am folosit config-ul default de raspberrypi3_64 ca baza
   - Am adaugat pachete de python3, flask si libgpiod

2. Kernel Linux 6.6
   - Versiunea: 6.6.68
   - Localversion: -si-andrei_rares.duca
   - Mentiune: Din cauza unor probleme de compatibilitate cu consola seriala
     in QEMU, se foloseste kernelul vmlinuz-test din schelet pentru rulare.

3. Aplicatii in overlay/
   Codul aplicatiei e in folderul overlay/, care se copiaza peste rootfs la build.
   
   a) Server Web (/srv/web_server.py)
      - Python + Flask
      - Asculta pe portul 80
      - Are un endpoint care comunica cu daemonul de GPIO
      - Interfata (index.html) proiecteaza un brad si face request-uri 
        la server pentru a vedea ce beculete sunt aprinse

   b) GPIO Daemon (/srv/gpio_daemon.py)
      - Python cu libgpiod
      - Controleaza direct pinii GPIO
      - Are mai multe pattern-uri pentru leduri (chase, blink, random)
      - Comunica cu serverul web printr-un socket in /tmp/gpio_control.sock

   c) Scripturi init (overlay/etc/init.d/)
      - S90gpio_daemon - porneste daemonul GPIO la boot
      - S91web_server - porneste serverul web la boot


Construirea imaginii

Am folosit buildroot pentru generarea rootfs + kernel
Rezultatele sunt in output/images/


Pasi de testare:

1. dezarhivam binarele (bin_archive.tar.xz)

2. pornim GPIO Viewer:
   python3 gpio-viewer.py &

3. pornim QEMU:
   ./launch-tema2.sh --kernel vmlinuz-test

4. autentificare:
   - User: root
   - Parola: tema2025

5. test kernel:
   uname -a

6. test servicii:
   ps | grep python

7. test interfata web:
   - trebuie folosit SSH tunnel:
     ssh -L 8888:localhost:8888 student@<IP_VM>
   - pe masina host, deschidem browser-ul la: http://localhost:8888
