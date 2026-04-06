#
# Copyright (C) 2026 pdnguyen of HCMC University of Technology VNU-HCM.
# All rights reserved.
# This file is part of the CO3093/CO3094 course.
#
# AsynapRous release
#
# The authors hereby grant to Licensee personal permission to use
# and modify the Licensed Source Code for the sole purpose of studying
# while attending the course
#

"""
daemon.backend
~~~~~~~~~~~~~~~~~

This module provides a backend object to manage and persist backend daemon. 
It implements a basic backend server using Python's socket and threading libraries.
It supports handling multiple client connections concurrently and routing requests using a
custom HTTP adapter.

Requirements:
--------------
- socket: provide socket networking interface.
- threading: Enables concurrent client handling via threads.
- response: response utilities.
- httpadapter: the class for handling HTTP requests.
- CaseInsensitiveDict: provides dictionary for managing headers or routes.


Notes:
------
- The server create daemon threads for client handling.
- The current implementation error handling is minimal, socket errors are printed to the console.
- The actual request processing is delegated to the HttpAdapter class.

Usage Example:
--------------
>>> create_backend("127.0.0.1", 9000, routes={})

"""

import socket
import threading
import argparse
import os
import asyncio
import inspect
import selectors

from .response import *
from .httpadapter import HttpAdapter
from .dictionary import CaseInsensitiveDict

sel = selectors.DefaultSelector()

mode_async = "threading"
VALID_ASYNC_MODES = {"threading", "callback", "coroutine"}

def handle_client(ip, port, conn, addr, routes):
    """
    Initializes an HttpAdapter instance and delegates the client handling logic to it.

    :param ip (str): IP address of the server.
    :param port (int): Port number the server is listening on.
    :param conn (socket.socket): Client connection socket.
    :param addr (tuple): client address (IP, port).
    :param routes (dict): Dictionary of route handlers.
    """
    print("[Backend] Invoke handle_client accepted connection from {}".format(addr))
    daemon = HttpAdapter(ip, port, conn, addr, routes)

    # Handle client
    daemon.handle_client(conn, addr, routes)


# Callback for handling new client (itself run in sync mode)
def handle_client_callback(server, ip, port, routes):
    """
    Initialize connection instance and delegates the client handling logic to it.

    :param ip (str): IP address of the server.
    :param port (int): Port number the server is listening on.
    :param routes (dict): Dictionary of route handlers.
    """
    try:
        conn, addr = server.accept()
    except BlockingIOError:
        return

    print("[Backend] Invoke handle_client_callback accepted connection from {}".format(addr))
    daemon = HttpAdapter(ip, port, conn, addr, routes)
    daemon.handle_client(conn, addr, routes)


# Coroutine async/await for handling new client
async def handle_client_coroutine(reader, writer):
    """
    Coroutine in async communication to initialize connection instance
    then delegates the client handling logic to it.

    :param reader (StreamReader): Stream reader wrapper.
    :param write (Stream write): Stream write wrapper.
    """
    addr = writer.get_extra_info("peername")
    print("[Backend] Invoke handle_client_coroutine accepted connection from {}".format(addr))

    daemon = HttpAdapter(None, None, None, addr, {})
    await daemon.handle_client_coroutine(reader, writer)
    writer.close()
    await writer.wait_closed()

async def async_server(ip="0.0.0.0", port=7000, routes={}):
    print("[Backend] async_server **ASYNC** listening on port {}".format(port))
    if routes != {}:
        print("[Backend] route settings")
        for key, value in routes.items():
            isCoFunc = ""
            if inspect.iscoroutinefunction(value):
               isCoFunc += "**ASYNC** "
            print("   + ('{}', '{}'): {}{}".format(key[0], key[1], isCoFunc, str(value)))

    async def connection_handler(reader, writer):
        addr = writer.get_extra_info("peername")
        print("[Backend] Invoke handle_client_coroutine accepted connection from {}".format(addr))
        daemon = HttpAdapter(ip, port, None, addr, routes)
        await daemon.handle_client_coroutine(reader, writer)
        writer.close()
        await writer.wait_closed()

    async_server = await asyncio.start_server(connection_handler, ip, port)
    async with async_server:
        await async_server.serve_forever()
    return


def run_backend(ip, port, routes):
    """
    Starts the backend server, binds to the specified IP and port, and listens for incoming
    connections. Each connection is handled in a separate thread. The backend accepts incoming
    connections and spawns a thread for each client.


    :param ip (str): IP address to bind the server.
    :param port (int): Port number to listen on.
    :param routes (dict): Dictionary of route handlers.
    """
    # This global variable to configure the asynchrnous mode or not
    global mode_async

    mode_async = os.getenv("ASYNC_MODE", mode_async).strip().lower()
    if mode_async not in VALID_ASYNC_MODES:
        print("[Backend] Invalid ASYNC_MODE='{}', fallback to 'threading'".format(mode_async))
        mode_async = "threading"

    print("[Backend] run_backend with mode={} routes={}".format(mode_async, routes))
    # Process async stream for registering the service and terminate
    if mode_async == "coroutine":

       asyncio.run(async_server(ip, port, routes))
       return

    # Process socket object
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        server.bind((ip, port))
        server.listen(50)

        print("[Backend] Listening on port {}".format(port))
        if routes != {}:
            print("[Backend] route settings")
            for key, value in routes.items():
               isCoFunc = ""
               if inspect.iscoroutinefunction(value):
                  isCoFunc += "**ASYNC** "
               print("   + ('{}', '{}'): {}{}".format(key[0], key[1], isCoFunc, str(value)))

        if mode_async == "callback":
            server.setblocking(False)
            sel.register(
                server,
                selectors.EVENT_READ,
                (handle_client_callback, ip, port, routes),
            )

        while True:
            # @bksysnet: We provide various mechanisms to handle client connection
            #            student can merge and provide dynamic selection later
            #            this provider simplify by using mode selection variable
            #            change global variable mode_async to select the mechanism
            if mode_async == "callback":
               # Callback implementation - event driven architecture
               events = sel.select(timeout=None)
               for key, _ in events:
                   callback, event_ip, event_port, event_routes = key.data
                   callback(key.fileobj, event_ip, event_port, event_routes)

            else:
               # Baseline multi-thread implementation
               conn, addr = server.accept()
               client_thread = threading.Thread(
                   target=handle_client,
                   args=(ip, port, conn, addr, routes),
                   daemon=True,
               )
               client_thread.start()

    except KeyboardInterrupt:
      print("[Backend] Shutdown requested")
    except socket.error as e:
      print("Socket error: {}".format(e))
    finally:
      try:
          if mode_async == "callback":
              sel.unregister(server)
      except Exception:
          pass
      server.close()

def create_backend(ip, port, routes={}):
    """
    Entry point for creating and running the backend server.

    :param ip (str): IP address to bind the server.
    :param port (int): Port number to listen on.
    :param routes (dict, optional): Dictionary of route handlers. Defaults to empty dict.
    """

    run_backend(ip, port, routes)